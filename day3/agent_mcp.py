"""Day 3 agent: the same loop as Day 2, but the tools now come from the MCP server.
It no longer imports tools.py. It asks the server what it offers and sends calls to it.
Needs the mock API running and ANTHROPIC_API_KEY set.
    ../.venv/bin/python agent_mcp.py [read|write] "Which open tickets are about refunds?"
"""
import asyncio
import os
import sys

import anthropic
from mcp.client import Client

from client_demo import server_params

MODEL = os.environ.get("AGENT_MODEL", "claude-sonnet-5-5")
MAX_STEPS = 10
SYSTEM = (
    "You are a support assistant with access to a ticketing system. "
    "Use the tools to look things up instead of guessing. "
    "If a tool fails, read the error message and try to fix your input once. "
    "If the system is unavailable, say so honestly and do not make up data. "
    "Only change a ticket when the user asks you to."
)


async def run_one(mcp, block):
    try:
        r = await mcp.call_tool(block.name, block.input)
        text, is_error = (r.content[0].text if r.content else ""), bool(r.is_error)
    except Exception as e:                          # e.g. the tool doesn't exist on this server
        text, is_error = f"could not call {block.name}: {e}", True
    print(f"   -> {block.name}({block.input})")
    print(f"      {'ERROR: ' if is_error else ''}{text[:150]}{'...' if len(text) > 150 else ''}")
    return {"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": is_error}


async def run_agent(claude, mcp, question):
    listed = await mcp.list_tools()                 # discovery: step 3 of the MCP flow
    tools = [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
             for t in listed.tools]
    print("tools from server:", [t["name"] for t in tools])
    messages = [{"role": "user", "content": question}]
    for step in range(1, MAX_STEPS + 1):
        response = claude.messages.create(
            model=MODEL, max_tokens=1024, system=SYSTEM, tools=tools, messages=messages)
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text"), step
        calls = [b for b in response.content if b.type == "tool_use"]
        print(f"step {step}: {len(calls)} tool call(s)")
        results = await asyncio.gather(*(run_one(mcp, b) for b in calls))   # keeps order
        messages.append({"role": "user", "content": list(results)})
    return "gave up, too many steps", MAX_STEPS


async def main():
    args = sys.argv[1:]
    mode = args.pop(0) if args and args[0] in ("read", "write") else "read"
    question = " ".join(args) or "Which open tickets are about refunds?"
    print(f"Q: {question}   (server mode: {mode})")
    async with Client(server_params(mode)) as mcp:
        answer, steps = await run_agent(anthropic.Anthropic(), mcp, question)
    print("A:", answer)
    print(f"(finished in {steps} step(s))")


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("no ANTHROPIC_API_KEY set")
    asyncio.run(main())
