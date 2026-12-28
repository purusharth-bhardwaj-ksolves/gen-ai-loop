"""Day 5, version C: the support agent on the Claude Agent SDK, with a human approval step before any change.
Tools come from the Day 3 MCP server (unchanged). Needs ANTHROPIC_API_KEY and the mock API running.
    .venv/bin/python sdk_agent.py "Close ticket 2001."
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient, PermissionResultAllow,
                              PermissionResultDeny, ResultMessage, TextBlock)

DAY3 = Path(__file__).resolve().parent.parent / "day3"
MODEL = os.environ.get("AGENT_MODEL", "claude-sonnet-5-5")
SERVER = "triage"                                     # the key below, so tools are named mcp__triage__<tool>
READ = {f"mcp__{SERVER}__{n}" for n in ("search_tickets", "get_ticket", "get_customer")}
WRITE = {f"mcp__{SERVER}__{n}" for n in ("update_ticket_status", "add_ticket_note")}
SYSTEM = ("You are a support assistant with access to a ticketing system. Use the tools to look things up "
          "instead of guessing. If a tool fails, read the error and try to fix your input once. If the system "
          "is unavailable, say so and do not make up data. Only change a ticket when the user asks you to.")


def decide(tool_name, tool_input, approve_fn):
    """The whole policy in one place: reads go through, writes need a human, anything else is refused."""
    if tool_name in READ:
        return PermissionResultAllow()
    if tool_name in WRITE:
        if approve_fn({"tool": tool_name.split("__")[-1], "input": tool_input}):
            return PermissionResultAllow()
        return PermissionResultDeny(message="REJECTED by the human reviewer. Nothing was changed.")
    return PermissionResultDeny(message=f"{tool_name} is not available.")


def make_options(approve_fn, workdir):
    async def can_use_tool(tool_name, tool_input, context):
        return decide(tool_name, tool_input, approve_fn)

    return ClaudeAgentOptions(
        model=MODEL, system_prompt=SYSTEM,
        tools=[],                                     # no built-in tools: no Bash, no files, no web
        setting_sources=[],                           # do NOT load this computer's Claude Code settings or hooks
        strict_mcp_config=True,                       # only the one server below, not the user's other connectors
        mcp_servers={SERVER: {"command": sys.executable, "args": [str(DAY3 / "server.py")],
                              "env": {"TRIAGE_MODE": "write", **{k: os.environ[k] for k in ("MOCK_API_URL",)
                                                                  if k in os.environ}}}},
        permission_mode="default",                    # never bypassPermissions
        can_use_tool=can_use_tool,
        max_turns=10, max_budget_usd=0.25,
        cwd=workdir)


async def ask(question, approve_fn):
    with tempfile.TemporaryDirectory() as workdir:   # an empty folder, so there is nothing to read
        out = {"answer": "", "turns": 0, "cost_usd": None}
        async with ClaudeSDKClient(options=make_options(approve_fn, workdir)) as client:
            await client.query(question)
            async for m in client.receive_response():
                if isinstance(m, AssistantMessage):
                    out["answer"] = "".join(b.text for b in m.content if isinstance(b, TextBlock)) or out["answer"]
                elif isinstance(m, ResultMessage):
                    out["turns"], out["cost_usd"] = m.num_turns, m.total_cost_usd
        return out


def ask_in_terminal(a):
    print(f"   APPROVAL NEEDED: {a['tool']} {a['input']}")
    return input("   Approve? [y/N] ").strip().lower() == "y"


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("no ANTHROPIC_API_KEY set")
    q = " ".join(sys.argv[1:]) or "Which open tickets are about refunds?"
    print("Q:", q)
    r = asyncio.run(ask(q, ask_in_terminal))
    print("A:", r["answer"], f"\n({r['turns']} turns, cost ${r['cost_usd']})")
