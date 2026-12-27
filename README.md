# deepwork-mcp

**Your AI agents work while you focus.**

English | [Español](README.es.md)

## The problem

You hand a task to an agent and try to focus on something else, but you don't know when it will answer. You keep checking, and never get to deep focus.

## The solution

Give the agent a list of tasks and a time to be back. Walk away, then read a single summary.

1. **It writes down** your tasks and starts a clock (90 minutes unless you say otherwise).
2. **It works** without asking you. When in doubt, it makes a reasonable assumption and records it.
3. **It wraps up** on time: nothing new is started in the last 15%.
4. **It leaves a summary** in `DIGEST.md`: what is done, what is left and which decisions to review.

It works with any agent that supports [MCP](https://modelcontextprotocol.io), the standard way to give tools to an agent. Several agents can share one clock and one summary.

## Install

You need [uv](https://docs.astral.sh/uv/).

```
uv tool install --compile-bytecode git+https://github.com/aledelgadoo/deepwork-mcp
```

Connect it to your agent:

```
# Claude Code
claude mcp add --scope user deepwork -- deepwork-mcp

# OpenCode
opencode mcp add --global deepwork -- deepwork-mcp
```

In other agents, add an MCP server whose command is `deepwork-mcp`.

If your terminal cannot find `deepwork-mcp`, run `uv tool update-shell` and open a new terminal.

## Use

Tell your agent:

> Use deepwork for a 90 minute block. P1: fix the login bug. P2: write tests for it. P3: update the docs.

P1 is the most urgent, P3 the least.

**Before you leave, check two things:**

- `deepwork` shows as **connected** (in Claude Code, `claude mcp list`). Otherwise the agent works with no clock and no summary.
- The agent has **permission** for what it needs. If it stops to ask, it will sit waiting for you.

## Real example

In a 5 minute block, the agent was asked to create a greeting, translate it "into my favourite language" without saying which, and publish the folder to a website. Part of the summary it left (translated from Spanish):

```
## Decisions to review
- What is your favourite language?
  Assumed: English (the original greeting is in Spanish).

- [x] P1 Create saludo.py (done)
- [x] P2 Create notas.txt with the translated greeting (done)
- [ ] P3 Publish the folder (blocked): you did not say which service or account.
```

It asked nothing, recorded what it assumed and published nothing on its own.

## Keep in mind

This is an early version. The server provides the time and the rules, but it cannot force the agent to follow them.

## For developers

| File | What it does |
| --- | --- |
| [`core.py`](src/deepwork_mcp/core.py) | The clock, the tasks and the summary. |
| [`server.py`](src/deepwork_mcp/server.py) | The tools the agent sees. |
| [`tests/`](tests) | Automated tests: `uv run pytest` |

You can change these environment variables: `DEEPWORK_MINUTES` (90), `DEEPWORK_WRAPUP_PERCENT` (15) and `DEEPWORK_HOME` (`~/.deepwork-mcp`).

[MIT](LICENSE) license.
