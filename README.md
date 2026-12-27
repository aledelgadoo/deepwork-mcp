# deepwork-mcp

**Your agents work while you do deep work.**

English | [Español](README.es.md)

Chatting with an AI agent in real time means waiting for answers you cannot predict, and that waiting breaks your concentration. `deepwork-mcp` is an MCP server that turns it around: you hand over a batch of tasks, close the window, and come back at a fixed time to read one summary.

- **A real clock.** Agents have no sense of time. Every tool response tells them how long is left.
- **No interruptions.** Instead of asking you, the agent records the question, the assumption it took, and carries on.
- **One block, many agents.** Several sessions or projects share the same clock and the same summary.
- **A digest that survives.** `DIGEST.md` is updated on every change, so it is there even if an agent crashes.

> Status: early version (0.1). Covered by automated tests; not yet tried widely with real agents.

## Requirements

[uv](https://docs.astral.sh/uv/) and an agent that supports MCP.

## Install

Install the server once:

```
uv tool install --compile-bytecode git+https://github.com/aledelgadoo/deepwork-mcp
```

If your terminal cannot find `deepwork-mcp` afterwards, run this and open a new terminal:

```
uv tool update-shell
```

Then register it in your agent.

**Claude Code**

```
claude mcp add --scope user deepwork -- deepwork-mcp
```

**OpenCode**

```
opencode mcp add --global deepwork -- deepwork-mcp
```

**Other agents (`mcpServers` JSON file)**

```json
{
  "mcpServers": {
    "deepwork": {
      "command": "deepwork-mcp"
    }
  }
}
```

To update:

```
uv tool upgrade deepwork-mcp
```

### Check the connection before you leave

Make sure your agent shows `deepwork` as connected (in Claude Code, `claude mcp list` or `/mcp`). If it fails to connect, the agent will work **without the clock or the digest**. The server takes a few seconds to start; on a slow machine, raise your agent's MCP startup timeout (in Claude Code, the `MCP_TIMEOUT` environment variable, in milliseconds).

## Use

Tell your agent:

> Use deepwork for a 90 minute block. P1: fix the login bug. P2: write tests for it. P3: update the docs.

Agents that support MCP prompts can use the `deep_work` prompt instead.

**Before you leave**, allow the `deepwork` tools and whatever your tasks need in your agent's permission settings. An agent waiting on a permission dialog is stuck, and this server cannot answer it for you.

## Tools

| Tool | What it does |
| --- | --- |
| `start_block` | Starts a block, or joins the running one, and queues tasks. |
| `check_clock` | Minutes left, phase and open tasks. |
| `update_task` | Marks a task done, blocked or postponed. |
| `queue_question` | Saves a doubt and the assumption taken. |
| `finish_block` | Closes the agent's part and returns the digest. |

A block goes `IDLE` → `WORKING` → `WRAP_UP` (final 15%, no new tasks) → `FINISHED`.

## Configuration

| Environment variable | Default | Meaning |
| --- | --- | --- |
| `DEEPWORK_MINUTES` | `90` | Block length. |
| `DEEPWORK_WRAPUP_PERCENT` | `15` | Share of the block reserved for closing. |
| `DEEPWORK_HOME` | `~/.deepwork-mcp` | Where state and digests are stored. |

## Limits

An MCP server only answers when it is called. It cannot wake an agent, stop it, or force it to keep working: the rules it sends are instructions the agent is expected to follow.

## Development

```
uv sync
uv run pytest
```

## License

[MIT](LICENSE)
