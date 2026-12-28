import pytest

from deepwork_mcp.core import Deepwork, DeepworkError


class Clock:
    def __init__(self):
        self.seconds = 1_800_000_000.0

    def __call__(self):
        return self.seconds

    def advance(self, minutes):
        self.seconds += minutes * 60


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def work(tmp_path, clock, monkeypatch):
    monkeypatch.delenv("DEEPWORK_MINUTES", raising=False)
    monkeypatch.delenv("DEEPWORK_WRAPUP_PERCENT", raising=False)
    return Deepwork(tmp_path / "home", now=clock)


def start(work, **kwargs):
    return work.start_block([{"title": "Write docs", "priority": "P1"}], **kwargs)


def test_idle_before_any_block(work):
    assert work.check_clock()["phase"] == "IDLE"


def test_default_block_and_phases(work, clock):
    agent = start(work)["agent_id"]
    assert work.check_clock()["minutes_remaining"] == 90
    clock.advance(76)
    assert work.check_clock()["phase"] == "WORKING"
    clock.advance(1)
    assert work.check_clock()["phase"] == "WRAP_UP"
    clock.advance(30)
    assert work.check_clock(agent)["phase"] == "WRAP_UP"  # not cut off
    assert work.finish_block(agent)["phase"] == "FINISHED"


def test_duration_from_environment(work, monkeypatch):
    monkeypatch.setenv("DEEPWORK_MINUTES", "50")
    assert start(work)["minutes_remaining"] == 50


def test_agents_share_the_clock(work, clock):
    first = start(work, project="a", duration_minutes=60)
    clock.advance(20)
    second = start(work, project="b", duration_minutes=10)
    assert second["joined_existing_block"]
    assert second["minutes_remaining"] == 40
    assert second["agent_id"] != first["agent_id"]


def test_cannot_touch_another_agents_task(work):
    first = start(work)
    second = start(work)
    with pytest.raises(DeepworkError):
        work.update_task(second["agent_id"], first["open_tasks"][0]["id"], "done")


def test_no_new_tasks_in_wrap_up(work, clock):
    first = start(work)
    clock.advance(80)
    with pytest.raises(DeepworkError, match="WRAP_UP"):
        start(work)
    with pytest.raises(DeepworkError):
        work.update_task(first["agent_id"], first["open_tasks"][0]["id"], "in_progress")


def test_finish_refused_while_there_is_time_and_open_tasks(work):
    agent = start(work)["agent_id"]
    with pytest.raises(DeepworkError, match="still time"):
        work.finish_block(agent)


def test_finish_in_wrap_up_postpones_open_tasks(work, clock):
    agent = start(work)["agent_id"]
    clock.advance(80)
    result = work.finish_block(agent, "Ran out of time.")
    assert "(postponed)" in result["digest"]
    assert "Ran out of time." in result["digest"]


def test_abandoned_block_is_replaced_once_expired(work, clock):
    start(work)
    clock.advance(120)
    again = start(work)
    assert not again["joined_existing_block"]
    assert again["minutes_remaining"] == 90


def test_digest_is_returned_and_no_file_is_written(work, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    agent = start(work)["agent_id"]
    work.queue_question(agent, "Which format?", "Markdown")
    task = work.check_clock(agent)["open_tasks"][0]["id"]
    work.update_task(agent, task, "done")
    digest = work.finish_block(agent)["digest"]
    assert "Which format?" in digest and "Assumed: Markdown" in digest
    assert not list(tmp_path.rglob("*.md"))


def test_failed_request_changes_nothing(work):
    with pytest.raises(DeepworkError):
        work.start_block([{"title": "x", "priority": "P9"}])
    with pytest.raises(DeepworkError):
        start(work, duration_minutes=0)
    assert work.check_clock()["phase"] == "IDLE"


def test_a_finished_block_is_not_reused(work, clock):
    agent = start(work)["agent_id"]
    clock.advance(20)
    task = work.check_clock(agent)["open_tasks"][0]["id"]
    work.update_task(agent, task, "done")
    assert work.finish_block(agent)["phase"] == "FINISHED"
    again = start(work, duration_minutes=30)
    assert not again["joined_existing_block"]
    assert again["minutes_remaining"] == 30


def test_agent_can_come_back_to_its_block_before_time(work, clock):
    agent = start(work)["agent_id"]
    clock.advance(20)
    task = work.check_clock(agent)["open_tasks"][0]["id"]
    work.update_task(agent, task, "done")
    work.finish_block(agent, "First round.")
    back = start(work, agent_id=agent)
    assert back["joined_existing_block"] and back["phase"] == "WORKING"
    work.update_task(agent, back["open_tasks"][0]["id"], "done")
    assert "First round." in work.finish_block(agent)["digest"]
