"""MCP server: five tools and one prompt over the core."""

from __future__ import annotations

from typing import Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from typing_extensions import NotRequired, TypedDict

from .core import Deepwork, DeepworkError

RULES = """\
You are working inside a deep work block. The user is away and will come back
when it ends. Follow these rules.

1. Before calling start_block, check permissions. List the tools, commands, folders,
   network access and accounts the tasks are likely to need. If any of them may
   require the user's approval, tell them now and wait for their answer: this is
   the only moment you may ask. If nothing needs approval, say so and carry on.
   Then call start_block with your task list, before doing any work, and keep the
   agent_id. If the user gave a goal instead of a list, split it into tasks yourself.
2. Work by priority: P1, then P2, then P3.
3. Never wait for the user. When in doubt, choose a reasonable assumption, record
   it with queue_question and carry on.
4. Assumptions are only for reversible choices. Never delete data, publish, send,
   deploy or spend money on an assumption: mark that task blocked and move on.
5. You have no internal clock. Call check_clock between tasks and after any long step.
6. Report each task with update_task as soon as its state changes.
7. In WRAP_UP, open nothing new. Leave the work in a consistent state.
8. End with finish_block and show the user the digest it returns.
"""


class Task(TypedDict):
    title: str
    priority: NotRequired[Literal["P1", "P2", "P3"]]


mcp = FastMCP("deepwork", instructions=RULES)


def _run(operation: str, **arguments) -> dict:
    try:
        return getattr(Deepwork(), operation)(**arguments)
    except DeepworkError as error:
        raise ToolError(str(error)) from None


@mcp.tool
def start_block(
    tasks: list[Task],
    project: str = "default",
    agent_id: int | None = None,
    project_dir: str | None = None,
    duration_minutes: float | None = None,
    wrapup_percent: float | None = None,
    new_block: bool = False,
) -> dict:
    """Start the timed block, or join the one already running, and queue your tasks.

    Call this before doing any work, but first tell the user about any permission
    the tasks may need that you might not have. Returns your agent_id, which the
    other tools need.

    Args:
        tasks: Your tasks, each with a title and a priority (P1, P2 or P3).
        project: Short name of what you are working on, shown in the digest.
        agent_id: Only to add tasks to the agent_id you already have.
        project_dir: Absolute path of your project, to also write DIGEST.md there.
        duration_minutes: Block length. Set it only if the user asked. Default 90.
            Ignored when joining a running block.
        wrapup_percent: Final share of the block reserved for closing. Default 15.
        new_block: Discard the running block's clock and start over. Only if the
            user asked for a new block.
    """
    return _run(
        "start_block",
        tasks=[dict(t) for t in tasks],
        project=project,
        agent_id=agent_id,
        project_dir=project_dir,
        duration_minutes=duration_minutes,
        wrapup_percent=wrapup_percent,
        new_block=new_block,
    )


@mcp.tool
def check_clock(agent_id: int | None = None) -> dict:
    """Minutes left, current phase, what to do now and your open tasks."""
    return _run("check_clock", agent_id=agent_id)


@mcp.tool
def update_task(
    agent_id: int,
    task_id: int,
    status: Literal["pending", "in_progress", "done", "blocked", "postponed"],
    note: str | None = None,
) -> dict:
    """Record a task's state. For blocked or postponed, say why in the note."""
    return _run("update_task", agent_id=agent_id, task_id=task_id, status=status, note=note)


@mcp.tool
def queue_question(
    agent_id: int, question: str, assumption: str, task_id: int | None = None
) -> dict:
    """Save a doubt and the assumption you took, instead of interrupting the user."""
    return _run(
        "queue_question",
        agent_id=agent_id,
        question=question,
        assumption=assumption,
        task_id=task_id,
    )


@mcp.tool
def finish_block(agent_id: int, summary: str = "") -> dict:
    """Close your part of the block and get the digest.

    Refused while there is still working time and you have open tasks.

    Args:
        agent_id: The id start_block gave you.
        summary: Executive summary of what you did, what is left and what the user
            should check first.
    """
    return _run("finish_block", agent_id=agent_id, summary=summary)


@mcp.prompt
def deep_work(tasks: str, minutes: int = 90) -> str:
    """Start a deep work block with a list of tasks."""
    return (
        f"{RULES}\nStart a block of {minutes} minutes with these tasks, "
        f"ordering them by priority:\n\n{tasks}"
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
