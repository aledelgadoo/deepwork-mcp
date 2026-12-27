"""Runs the real server as a subprocess over stdio, as an agent would."""

import asyncio
import os
import sys

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


def test_full_block_over_stdio(tmp_path):
    async def run():
        transport = StdioTransport(
            command=sys.executable,
            args=["-m", "deepwork_mcp.server"],
            env={**os.environ, "DEEPWORK_HOME": str(tmp_path)},
        )
        async with Client(transport) as client:
            names = {tool.name for tool in await client.list_tools()}
            assert names == {
                "start_block",
                "check_clock",
                "update_task",
                "queue_question",
                "finish_block",
            }
            assert [p.name for p in await client.list_prompts()] == ["deep_work"]

            started = (
                await client.call_tool("start_block", {"tasks": [{"title": "Demo"}]})
            ).data
            agent, task = started["agent_id"], started["open_tasks"][0]["id"]

            early = await client.call_tool(
                "finish_block", {"agent_id": agent}, raise_on_error=False
            )
            assert early.is_error and "still time" in early.content[0].text

            await client.call_tool(
                "update_task", {"agent_id": agent, "task_id": task, "status": "done"}
            )
            finished = (await client.call_tool("finish_block", {"agent_id": agent})).data
            assert "- [x] P2 Demo (done)" in finished["digest"]

    asyncio.run(run())
