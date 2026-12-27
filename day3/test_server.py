"""Checks the server's permission model. No API key needed.
Run:  ../.venv/bin/python test_server.py
It starts the mock API and the server itself, and shuts the API down at the end.
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from mcp.client import Client

from client_demo import server_params

HERE = Path(__file__).resolve().parent
API = "http://127.0.0.1:8001"
LOG = Path(tempfile.mkdtemp()) / "audit.log"       # test log, so the real one stays clean
ENV = {"TRIAGE_AUDIT_LOG": str(LOG)}
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    passed, failed = passed + ok, failed + (not ok)
    print(("PASS  " if ok else "FAIL  ") + name + (f"\n        {detail}" if detail and not ok else ""))


async def call(client, tool, args):
    """Returns (is_error, text). A refused or unknown tool may come back as an error result or an exception."""
    try:
        r = await client.call_tool(tool, args)
        return bool(r.is_error), r.content[0].text if r.content else ""
    except Exception as e:
        return True, str(e)


async def tests():
    async with Client(server_params("read", ENV)) as c:
        names = [t.name for t in (await c.list_tools()).tools]
        check("1. read mode lists only the 3 read tools",
              names == ["search_tickets", "get_ticket", "get_customer"], str(names))
        err, text = await call(c, "get_ticket", {"ticket_id": 2001})
        check("2. read mode: a read tool works", not err and "Refund" in text, text)
        err, text = await call(c, "update_ticket_status", {"ticket_id": 2001, "status": "closed"})
        status = httpx.get(f"{API}/tickets/2001").json()["status"]
        check("3. read mode: a write call is refused and the ticket is unchanged",
              err and status == "open", f"error={err} status={status}")
        denied = [json.loads(x) for x in LOG.read_text().splitlines()
                  if "update_ticket_status" in x and "DENIED" in x]
        check("3b. that refused write over MCP is in the audit log as DENIED",
              len(denied) == 1 and denied[0]["mode"] == "read" and "read mode" in text, f"{denied} / {text}")
        err, text = await call(c, "get_ticket", {"ticket_id": 9999})
        check("4. real errors come back as errors with a clear message", err and "9999" in text, text)
        body = (await c.read_resource("kb://refund-policy")).contents[0].text
        check("5. a KB article can be read as a resource", "Pro plan" in body, body)

    async with Client(server_params("write", ENV)) as c:
        names = [t.name for t in (await c.list_tools()).tools]
        check("6. write mode lists all 5 tools", len(names) == 5 and "add_ticket_note" in names, str(names))
        err, text = await call(c, "update_ticket_status", {"ticket_id": 2001, "status": "closed"})
        status = httpx.get(f"{API}/tickets/2001").json()["status"]
        check("7. write mode: a valid write goes through", not err and status == "closed", f"{text} / {status}")
        err, text = await call(c, "update_ticket_status", {"ticket_id": 2001, "status": "done"})
        status = httpx.get(f"{API}/tickets/2001").json()["status"]
        check("8. write mode: a bad status value is rejected", err and status == "closed", f"{err} {status}")


def direct_guard_test():
    """Even if the tool were somehow reachable, the function itself must refuse in read mode."""
    code = ("import server\n"
            "try:\n    server.update_ticket_status(2001, 'closed')\n    print('ALLOWED')\n"
            "except Exception as e:\n    print('REFUSED' if 'read mode' in str(e) else 'OTHER ' + str(e))\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True,
                         env={**os.environ, "TRIAGE_MODE": "read", **ENV}).stdout.strip()
    status = httpx.get(f"{API}/tickets/2001").json()["status"]
    check("9. read mode: calling the write function directly is refused too",
          out == "REFUSED" and status == "closed", f"{out} / {status}")


def other_tests():
    lines = [json.loads(x) for x in LOG.read_text().splitlines()]
    denied = [x for x in lines if x["outcome"].startswith("DENIED")]
    check("10. audit log records refused writes", len(denied) >= 1, str(lines[-3:]))
    check("11. audit log records allowed calls with tool, args and mode",
          any(x["tool"] == "get_ticket" and x["args"] == {"ticket_id": 2001} and x["mode"] == "read"
              and x["outcome"] == "ok" for x in lines))
    bad = subprocess.run([sys.executable, "server.py"], cwd=HERE, capture_output=True, text=True,
                         env={**os.environ, "TRIAGE_MODE": "admin", **ENV})
    check("12. an unknown mode stops the server instead of guessing", bad.returncode != 0, bad.stderr)


api = subprocess.Popen([sys.executable, "-m", "uvicorn", "mock_api:app", "--port", "8001", "--log-level", "warning"],
                       cwd=HERE.parent / "day2")
try:
    for _ in range(50):
        try:
            httpx.get(f"{API}/customers/1", timeout=1)
            break
        except httpx.HTTPError:
            time.sleep(0.2)
    httpx.post(f"{API}/admin/reset")
    asyncio.run(tests())
    direct_guard_test()
    other_tests()
    httpx.post(f"{API}/admin/reset")
finally:
    api.terminate()
    api.wait()
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
