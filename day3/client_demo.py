"""Connects to the triage server over stdio, lists what it offers and tries one call.
Needs the mock API running (cd ../day2 && ../.venv/bin/python -m uvicorn mock_api:app --port 8001).
Run:  ../.venv/bin/python client_demo.py [read|write]
"""
import asyncio
import os
import sys
from pathlib import Path

from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

HERE = Path(__file__).resolve().parent


def server_params(mode, extra_env=None):
    # The server gets only what it needs. Not the whole environment, so it never sees ANTHROPIC_API_KEY.
    env = {"TRIAGE_MODE": mode, **(extra_env or {})}
    for name in ("MOCK_API_URL", "TRIAGE_AUDIT_LOG"):
        if name in os.environ and name not in env:
            env[name] = os.environ[name]
    return StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py")], env=env)


async def main(mode):
    async with Client(server_params(mode)) as client:
        tools = await client.list_tools()
        print(f"Tools in {mode} mode:", [t.name for t in tools.tools])
        resources = await client.list_resources()
        print("Resources:", [str(r.uri) for r in resources.resources])
        result = await client.call_tool("get_ticket", {"ticket_id": 2001})
        print("get_ticket 2001 ->", result.content[0].text[:150])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "read"))
