"""Block clock, tasks and digest. No MCP code here.

The words used in this file:

- block: one timed work session. There is one current block at a time.
- agent: one AI session taking part in the block. Several can join.
- task: something an agent has to do, with a priority (P1, P2 or P3).
- question: a doubt an agent had, plus the assumption it made to carry on.
- digest: the summary finish_block returns, for the user to read in the chat.
  It is not written to any file.

A block is in one of these phases, worked out from the clock:
IDLE (no block), WORKING, WRAP_UP (closing, no new tasks) and FINISHED.

State lives in one SQLite file so that several agent sessions, each running its
own server process, share the same block.
"""

from __future__ import annotations

import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterator

DEFAULT_MINUTES = 90
DEFAULT_WRAPUP_PERCENT = 15

PRIORITIES = ("P1", "P2", "P3")
STATUSES = ("pending", "in_progress", "done", "blocked", "postponed")
OPEN_STATUSES = ("pending", "in_progress")

INSTRUCTIONS = {
    "IDLE": "No active block. Call start_block to begin one.",
    "WORKING": (
        "Keep working on your open tasks, P1 first. Do not stop to ask the user: "
        "use queue_question. Call check_clock between tasks."
    ),
    "WRAP_UP": (
        "Do not start new tasks. Finish or safely park what is in progress, "
        "mark the rest postponed, then call finish_block."
    ),
    "FINISHED": "The block is over. Stop working and give the user the digest.",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS blocks (
    id INTEGER PRIMARY KEY,
    started_at REAL NOT NULL,
    minutes REAL NOT NULL,
    wrapup_percent REAL NOT NULL,
    replaced INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY,
    block_id INTEGER NOT NULL,
    project TEXT NOT NULL,
    summary TEXT,
    closed INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY,
    agent_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    priority TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    note TEXT
);
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY,
    agent_id INTEGER NOT NULL,
    task_id INTEGER,
    question TEXT NOT NULL,
    assumption TEXT NOT NULL
);
"""


class DeepworkError(Exception):
    """A request the agent can correct; the message says how."""


def default_home() -> Path:
    return Path(os.environ.get("DEEPWORK_HOME") or Path.home() / ".deepwork-mcp")


def _env_number(name: str, fallback: float) -> float:
    raw = os.environ.get(name)
    if not raw:
        return fallback
    try:
        return float(raw)
    except ValueError:
        raise DeepworkError(f"{name} must be a number, got {raw!r}.") from None


class Deepwork:
    def __init__(self, home: Path | None = None, now: Callable[[], float] = time.time):
        self.home = Path(home) if home else default_home()
        self.now = now
        self.home.mkdir(parents=True, exist_ok=True)
        self.db_path = self.home / "deepwork.db"
        db = sqlite3.connect(self.db_path, timeout=30)
        try:
            db.executescript(SCHEMA)
        finally:
            db.close()

    # ---- the five operations -------------------------------------------------

    def start_block(
        self,
        tasks: list[dict],
        project: str = "default",
        agent_id: int | None = None,
        duration_minutes: float | None = None,
        wrapup_percent: float | None = None,
        new_block: bool = False,
    ) -> dict:
        cleaned = [self._clean_task(t) for t in tasks]
        if not cleaned:
            raise DeepworkError("Give at least one task.")

        with self._tx() as db:
            block = self._current(db)
            # A running block is joined while someone is still working in it. Once
            # everyone has finished, or the time is up, the next one starts afresh.
            # An agent that passes its agent_id can still come back before time.
            joining = (
                block is not None
                and not new_block
                and self._remaining(block) > 0
                and (agent_id is not None or self._phase(db, block) != "FINISHED")
            )

            if joining:
                if agent_id is not None:
                    self._agent(db, block, agent_id)
                    db.execute("UPDATE agents SET closed = 0 WHERE id = ?", (agent_id,))
                if self._phase(db, block) == "WRAP_UP":
                    raise DeepworkError(
                        "The block is in WRAP_UP: no new tasks. Finish what is open."
                    )
            else:
                if agent_id is not None:
                    raise DeepworkError(
                        "That block is over. Call start_block again without agent_id."
                    )
                minutes = (
                    duration_minutes
                    if duration_minutes is not None
                    else _env_number("DEEPWORK_MINUTES", DEFAULT_MINUTES)
                )
                percent = (
                    wrapup_percent
                    if wrapup_percent is not None
                    else _env_number("DEEPWORK_WRAPUP_PERCENT", DEFAULT_WRAPUP_PERCENT)
                )
                if not minutes > 0:
                    raise DeepworkError("duration_minutes must be greater than 0.")
                if not 0 <= percent < 100:
                    raise DeepworkError("wrapup_percent must be between 0 and 99.")
                if block is not None:
                    db.execute("UPDATE blocks SET replaced = 1 WHERE id = ?", (block["id"],))
                db.execute(
                    "INSERT INTO blocks (started_at, minutes, wrapup_percent) VALUES (?, ?, ?)",
                    (self.now(), minutes, percent),
                )
                block = self._current(db)

            if agent_id is None:
                agent_id = db.execute(
                    "INSERT INTO agents (block_id, project) VALUES (?, ?)",
                    (block["id"], project),
                ).lastrowid

            for title, priority in cleaned:
                db.execute(
                    "INSERT INTO tasks (agent_id, title, priority) VALUES (?, ?, ?)",
                    (agent_id, title, priority),
                )
            result = self._status(db, block, agent_id)

        result["agent_id"] = agent_id
        result["joined_existing_block"] = joining
        return result

    def check_clock(self, agent_id: int | None = None) -> dict:
        with self._tx() as db:
            block = self._current(db)
            if block is None:
                return self._status(db, None, None)
            if agent_id is not None:
                self._agent(db, block, agent_id)
            return self._status(db, block, agent_id)

    def update_task(
        self, agent_id: int, task_id: int, status: str, note: str | None = None
    ) -> dict:
        if status not in STATUSES:
            raise DeepworkError(f"status must be one of: {', '.join(STATUSES)}.")
        with self._tx() as db:
            block = self._require_block(db)
            self._agent(db, block, agent_id)
            task = self._task(db, agent_id, task_id)
            if (
                status == "in_progress"
                and task["status"] != "in_progress"
                and self._phase(db, block) != "WORKING"
            ):
                raise DeepworkError("No new tasks can be opened now. Finish what is open.")
            db.execute(
                "UPDATE tasks SET status = ?, note = COALESCE(?, note) WHERE id = ?",
                (status, note, task_id),
            )
            return self._status(db, block, agent_id)

    def queue_question(
        self, agent_id: int, question: str, assumption: str, task_id: int | None = None
    ) -> dict:
        if not question.strip() or not assumption.strip():
            raise DeepworkError("Both question and assumption are required.")
        with self._tx() as db:
            block = self._require_block(db)
            self._agent(db, block, agent_id)
            if task_id is not None:
                self._task(db, agent_id, task_id)
            db.execute(
                "INSERT INTO questions (agent_id, task_id, question, assumption) "
                "VALUES (?, ?, ?, ?)",
                (agent_id, task_id, question.strip(), assumption.strip()),
            )
            return self._status(db, block, agent_id)

    def finish_block(self, agent_id: int, summary: str = "") -> dict:
        with self._tx() as db:
            block = self._require_block(db)
            self._agent(db, block, agent_id)
            open_tasks = self._open_tasks(db, agent_id)
            if open_tasks:
                if self._phase(db, block) == "WORKING":
                    ids = ", ".join(str(t["id"]) for t in open_tasks)
                    raise DeepworkError(
                        f"There is still time and these tasks are open: {ids}. "
                        "Keep working, or mark each one blocked or postponed with a note."
                    )
                db.execute(
                    "UPDATE tasks SET status = 'postponed', "
                    "note = COALESCE(note, 'Not finished when the block closed.') "
                    "WHERE agent_id = ? AND status IN ('pending', 'in_progress')",
                    (agent_id,),
                )
            db.execute(
                "UPDATE agents SET closed = 1, summary = COALESCE(?, summary) WHERE id = ?",
                (summary.strip() or None, agent_id),
            )
            digest = self._render(db, block)
            result = self._status(db, block, agent_id)

        result["digest"] = digest
        result["instruction"] = (
            "Your part is closed. Stop working and reply to the user with the whole "
            "digest: it is not saved to any file."
        )
        return result

    # ---- internals -----------------------------------------------------------

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.db_path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.execute("COMMIT")
        finally:
            db.close()  # an uncommitted transaction is rolled back

    @staticmethod
    def _clean_task(task: dict) -> tuple[str, str]:
        title = str(task.get("title", "")).strip()
        priority = str(task.get("priority", "P2")).upper()
        if not title:
            raise DeepworkError("Every task needs a title.")
        if priority not in PRIORITIES:
            raise DeepworkError("priority must be P1, P2 or P3.")
        return title, priority

    def _current(self, db) -> sqlite3.Row | None:
        return db.execute(
            "SELECT * FROM blocks WHERE replaced = 0 ORDER BY id DESC LIMIT 1"
        ).fetchone()

    def _require_block(self, db) -> sqlite3.Row:
        block = self._current(db)
        if block is None:
            raise DeepworkError(INSTRUCTIONS["IDLE"])
        return block

    def _agent(self, db, block, agent_id: int) -> sqlite3.Row:
        row = db.execute(
            "SELECT * FROM agents WHERE id = ? AND block_id = ?", (agent_id, block["id"])
        ).fetchone()
        if row is None:
            raise DeepworkError(f"agent_id {agent_id} is not part of the current block.")
        return row

    def _task(self, db, agent_id: int, task_id: int) -> sqlite3.Row:
        row = db.execute(
            "SELECT * FROM tasks WHERE id = ? AND agent_id = ?", (task_id, agent_id)
        ).fetchone()
        if row is None:
            raise DeepworkError(f"Task {task_id} is not one of your tasks.")
        return row

    def _open_tasks(self, db, agent_id: int) -> list[sqlite3.Row]:
        return db.execute(
            "SELECT * FROM tasks WHERE agent_id = ? AND status IN (?, ?) "
            "ORDER BY status != 'in_progress', priority, id",
            (agent_id, *OPEN_STATUSES),
        ).fetchall()

    def _remaining(self, block) -> float:
        """Minutes left; negative once the time is up."""
        return block["minutes"] - (self.now() - block["started_at"]) / 60

    def _phase(self, db, block) -> str:
        if block is None:
            return "IDLE"
        remaining = self._remaining(block)
        still_open = db.execute(
            "SELECT COUNT(*) FROM agents WHERE block_id = ? AND closed = 0", (block["id"],)
        ).fetchone()[0]
        if not still_open:
            return "FINISHED"
        if remaining <= block["minutes"] * block["wrapup_percent"] / 100:
            return "WRAP_UP"
        return "WORKING"

    def _status(self, db, block, agent_id: int | None) -> dict:
        phase = self._phase(db, block)
        status: dict = {"phase": phase, "instruction": INSTRUCTIONS[phase]}
        if block is None:
            return status
        remaining = self._remaining(block)
        status["minutes_remaining"] = round(max(remaining, 0), 1)
        status["ends_at"] = _clock_time(block["started_at"] + block["minutes"] * 60)
        if remaining <= 0 and phase == "WRAP_UP":
            status["instruction"] = "Time is up. " + INSTRUCTIONS["WRAP_UP"]
        if agent_id is not None:
            status["open_tasks"] = [
                {k: t[k] for k in ("id", "title", "priority", "status")}
                for t in self._open_tasks(db, agent_id)
            ]
        return status

    def _render(self, db, block) -> str:
        agents = db.execute(
            "SELECT * FROM agents WHERE block_id = ? ORDER BY id", (block["id"],)
        ).fetchall()
        lines = [
            f"# Deep work digest, block {block['id']}",
            "",
            f"Started {_clock_time(block['started_at'])}, "
            f"ends {_clock_time(block['started_at'] + block['minutes'] * 60)} "
            f"({block['minutes']:g} min).",
        ]

        questions = db.execute(
            "SELECT q.*, a.project FROM questions q JOIN agents a ON a.id = q.agent_id "
            "WHERE a.block_id = ? ORDER BY q.id",
            (block["id"],),
        ).fetchall()
        if questions:
            lines += ["", "## Decisions to review", ""]
            for q in questions:
                task = f", task {q['task_id']}" if q["task_id"] else ""
                lines.append(f"- **{q['question']}** ({q['project']}{task})")
                lines.append(f"  Assumed: {q['assumption']}")

        for agent in agents:
            state = "closed" if agent["closed"] else "still working"
            lines += ["", f"## {agent['project']} (agent {agent['id']}, {state})"]
            if agent["summary"]:
                lines += ["", agent["summary"]]
            lines.append("")
            tasks = db.execute(
                "SELECT * FROM tasks WHERE agent_id = ? ORDER BY priority, id", (agent["id"],)
            ).fetchall()
            for t in tasks:
                note = f": {t['note']}" if t["note"] else ""
                lines.append(
                    f"- [{'x' if t['status'] == 'done' else ' '}] "
                    f"{t['priority']} {t['title']} ({t['status']}){note}"
                )
        return "\n".join(lines) + "\n"


def _clock_time(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")

