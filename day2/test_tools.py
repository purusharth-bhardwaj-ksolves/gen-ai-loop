"""Tests the tools and the error layer directly. No API key needed.
Run:  .venv/bin/python test_tools.py
It starts the mock API itself and shuts it down at the end.
"""
import json
import subprocess
import sys
import time

import httpx

import tools
from error_layer import BASE_URL, run_tool

passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
    print(("PASS  " if ok else "FAIL  ") + name + (f"\n        {detail}" if detail else ""))


def run(name, args):
    return run_tool(tools.FUNCTIONS, name, args)


def set_mode(mode):
    httpx.post(BASE_URL + "/admin/failure", json={"mode": mode})


server = subprocess.Popen([sys.executable, "-m", "uvicorn", "mock_api:app", "--port", "8001",
                           "--log-level", "warning"])
try:
    for _ in range(50):                      # wait until the server answers
        try:
            httpx.get(BASE_URL + "/customers/1", timeout=1)
            break
        except httpx.HTTPError:
            time.sleep(0.2)

    # 1. normal search is paginated and says how much is hidden
    text, err = run("search_tickets", {"keyword": "refund"})
    data = json.loads(text)
    check("search returns one page with total and next_page",
          not err and len(data["tickets"]) == 10 and data["total"] == 12 and data.get("next_page") == 2,
          f"showing {data.get('showing')}, next_page={data.get('next_page')}")

    text, err = run("search_tickets", {"keyword": "refund", "page": 2})
    check("page 2 has the rest and no next_page",
          not err and len(json.loads(text)["tickets"]) == 2 and "next_page" not in json.loads(text))

    # 2. very long ticket body is cut, and says so
    text, err = run("get_ticket", {"ticket_id": 2060})
    check("long ticket body is truncated with a note", not err and "truncated" in text and len(text) < 2500,
          f"result length {len(text)}")

    # 3. real errors become clear messages (and are marked as errors)
    text, err = run("get_ticket", {"ticket_id": 9999})
    check("missing ticket gives a clear error", err and "not found" in text and "search_tickets" in text, text)

    text, err = run("update_ticket_status", {"ticket_id": 2001, "status": "done"})
    check("invalid status is rejected with a helpful message", err and "status" in text, text)

    text, err = run("get_ticket", {})
    check("missing argument gives a clear error", err and "bad arguments" in text, text)

    text, err = run("no_such_tool", {})
    check("unknown tool is handled", err and "unknown tool" in text, text)

    # 4. writes work
    text, err = run("update_ticket_status", {"ticket_id": 2001, "status": "closed"})
    check("status update works", not err and json.loads(text)["status"] == "closed")

    # 5. temporary failures are retried quietly
    set_mode("timeout_once")
    t0 = time.time()
    text, err = run("get_customer", {"customer_id": 1})
    check("one timeout is retried and then succeeds", not err and "Acme" in text,
          f"took {time.time() - t0:.1f}s")

    set_mode("error_once")
    text, err = run("get_customer", {"customer_id": 2})
    check("one server error is retried and then succeeds", not err and "Bright" in text)

    # 6. permanent failures give up politely, after the allowed tries
    set_mode("timeout_always")
    t0 = time.time()
    text, err = run("get_customer", {"customer_id": 1})
    check("constant timeouts end in a clear message", err and "Tried 3 times" in text,
          f"took {time.time() - t0:.1f}s: {text}")

    set_mode("error_always")
    text, err = run("get_customer", {"customer_id": 1})
    check("constant server errors end in a clear message", err and "Tried 3 times" in text, text)
    set_mode("none")
finally:
    server.terminate()
    server.wait(timeout=10)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
