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
4. **It replies with a summary** when it finishes: what is done, what is left and which decisions to review.

It works with any agent that supports [MCP](https://modelcontextprotocol.io), the standard way to give tools to an agent. Several agents can share one clock and one summary.

## Install

You need [uv](https://docs.astral.sh/uv/).

**1. Install the server**

```
uv tool install --compile-bytecode git+https://github.com/aledelgadoo/deepwork-mcp
```

**2. Let your computer find it**

```
uv tool update-shell
```

Then **close your terminal and your agent, and open them again**.

**3. Connect it to your agent**

```
# Claude Code
claude mcp add --scope user deepwork -- deepwork-mcp

# OpenCode
opencode mcp add --global deepwork -- deepwork-mcp
```

**OpenCode needs two extra settings**, or it fails to connect. In its config file, leave the `deepwork` entry like this:

```json
"deepwork": {
  "type": "local",
  "command": ["deepwork-mcp"],
  "protocol": "legacy",
  "timeout": { "startup": 60000 }
}
```

In other agents, add an MCP server whose command is `deepwork-mcp`. Tested with Claude Code and OpenCode.

**If you see `Connection closed`**, your agent cannot find the program. Use its full path instead of `deepwork-mcp`: `~/.local/bin/deepwork-mcp` (on Windows, `C:\Users\YOUR_USER\.local\bin\deepwork-mcp.exe`). In Claude Code, run `claude mcp remove deepwork --scope user` before adding it again.

## Use

You don't need to list the tasks. Pick whatever suits you.

**A list**, when you know what you want:

> Use deepwork for 90 minutes. P1: fix the login bug. P2: write tests for it.

P1 is the most urgent, P3 the least.

**A goal**, and the agent splits it into tasks:

> Use deepwork for 90 minutes. Goal: improve the tests of this project. Split the work into tasks and prioritise them yourself.

**Plan it together** (recommended if you are not sure yet):

> Help me plan a 90 minute block. Propose the tasks and ask me your questions now. When I say "go", start the block with deepwork.

### Before you leave

- **Permissions.** Before starting the clock, the agent should tell you which permissions it expects to need. Grant them or say no. It will not always guess right: if it later stops to ask, it will sit waiting for you.
- **Connection.** Check that `deepwork` shows as connected (in Claude Code, `claude mcp list`). Otherwise the agent works with no clock and no summary.
- **Leave it open.** You can stop watching, but don't close the agent or let your computer sleep.

### Keep in mind

- **How many tasks:** there is no limit; whatever does not fit in the time is postponed. Start with 3 to 5.
- **The clock is shared:** another session joins the block while someone is still working. Once everyone finishes, the next one starts afresh.
- **It may finish early:** it does not invent more work.
- **Several agents:** better in different projects, as nothing stops them from overwriting the same file.
- **The summary lives in the chat:** no file is created in your project. With several agents, the last one to finish has the complete summary.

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
