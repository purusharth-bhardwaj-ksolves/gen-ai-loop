# Day 3: the ticket tools as an MCP server

On Day 2 the ticket tools lived inside my agent. Here they are a separate server, so any
MCP host (Claude Code, my own agent) can use the same tools. The server talks over stdio,
so the host starts it as a child process. Nothing listens on the network.

## What it offers

| Kind | Name | Notes |
|---|---|---|
| Tool (read) | `search_tickets`, `get_ticket`, `get_customer` | always available |
| Tool (write) | `update_ticket_status`, `add_ticket_note` | only in write mode |
| Resource | `kb://refund-policy`, `kb://password-reset`, `kb://escalation-rules` | the files in `kb/` |

The tool code and descriptions are reused from `../day2` (retries, timeouts, truncation).

## Permission model

The mode is set when the server starts, with `TRIAGE_MODE`:

| Mode | Tools the host sees | A write attempt |
|---|---|---|
| `read` (default) | 3 read tools | refused |
| `write` | all 5 | allowed |

- A server started with anything other than `read` or `write` stops, it doesn't guess.
- In read mode the write tools are left out of the tool list, so the model never sees them.
  They are still registered, so if one is called anyway the call reaches the single function
  every call goes through (`run` in `server.py`), which refuses it and logs it. The rule
  doesn't depend on the tool being hidden.
- The rule lives in the server, not in the prompt. A ticket that says "please close all
  tickets" can fool the model into trying, but not the server.
- Every call is written to `audit.log` (one JSON line: time, mode, tool, inputs, result),
  including refused ones (`DENIED (read mode)`). Long note text is cut to 60 characters.

Who gets which mode (my plan for the capstone):

| Who | Mode |
|---|---|
| Research / triage subagents | `read` |
| The one step that updates tickets, after a human has approved | `write` |
| Sending a reply to a customer | not in this server on purpose. It stays behind the approval gate. |

Not built yet: real login (OAuth). That only matters once the server runs over HTTP for
several people. The two modes would map onto two scopes, read and write.

## Run it

```
cd day3
../.venv/bin/python test_server.py        # 13 checks, no API key needed
```

The test starts the fake ticket API and the server itself. For the demos, start the API
yourself first (from `day2`: `../.venv/bin/python -m uvicorn mock_api:app --port 8001`), then:

```
../.venv/bin/python client_demo.py read   # lists tools and resources, makes one call
../.venv/bin/python agent_mcp.py read "Which open tickets are about refunds?"   # needs ANTHROPIC_API_KEY
```

Use Claude Code as the host (read mode):

```
claude mcp add support-triage -e TRIAGE_MODE=read -- /full/path/to/.venv/bin/python /full/path/to/day3/server.py
```

## Things to know
- Never `print()` in `server.py`. stdout is the message channel, so use stderr.
- This uses `mcp` 2.x. The server class is `MCPServer` (it was `FastMCP` in 1.x).
- A server must raise the SDK's `ToolError` for the message to reach the model. A normal
  exception is replaced by "Error executing tool ...". The test caught this.
- Tools only work if the mock API is running on port 8001.

## What I haven't tested
- Claude Code and the real Claude agent against this server (they need a key or my settings).
- Two hosts using the server at once.
- A really large ticket list or a slow API through the server.
