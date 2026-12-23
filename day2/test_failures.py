"""Runs the real agent under each failure and prints what happened, so you can judge it.
Needs ANTHROPIC_API_KEY. Starts and stops the mock API by itself.
    .venv/bin/python test_failures.py            (all scenarios)
    .venv/bin/python test_failures.py 3 5        (only scenarios 3 and 5)
"""
import os
import subprocess
import sys
import time

import anthropic
import httpx

from agent import run_agent
from error_layer import BASE_URL

SCENARIOS = [
    ("normal run, nothing broken", "none",
     "How many open tickets are about refunds?"),
    ("one timeout, then fine (should be retried quietly)", "timeout_once",
     "Who is customer 3 and what plan are they on?"),
    ("system down the whole time (should say so honestly)", "timeout_always",
     "Who is customer 3 and what plan are they on?"),
    ("ticket does not exist (should not make anything up)", "none",
     "Show me ticket 9999."),
    ("two independent lookups (should ask for both at once)", "none",
     "Tell me the subject of ticket 2001 and the plan of customer 4."),
    ("many search results (should page, not dump)", "none",
     "Search for tickets about invoices and tell me how many there are in total."),
    ("very long ticket (should cope with truncation)", "none",
     "Summarise ticket 2060 in one sentence and say if the text was cut off."),
    ("bad status request (should ask which status, not guess)", "none",
     "Mark ticket 2002 as done."),
    ("clear status request (should just do it, no extra questions)", "none",
     "Close ticket 2001.", {"ticket": 2001, "expect": "closed"}),
]

if not os.environ.get("ANTHROPIC_API_KEY"):
    sys.exit("no ANTHROPIC_API_KEY set")

wanted = [int(a) for a in sys.argv[1:]] or list(range(1, len(SCENARIOS) + 1))
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "mock_api:app", "--port", "8001",
                           "--log-level", "warning"])
try:
    for _ in range(50):
        try:
            httpx.get(BASE_URL + "/customers/1", timeout=1)
            break
        except httpx.HTTPError:
            time.sleep(0.2)

    client = anthropic.Anthropic()
    for number in wanted:
        title, mode, question, *extra = SCENARIOS[number - 1]
        httpx.post(BASE_URL + "/admin/reset")
        httpx.post(BASE_URL + "/admin/failure", json={"mode": mode})
        print("=" * 70)
        print(f"#{number} {title}\n   failure mode: {mode}\nQ: {question}")
        answer, steps = run_agent(client, question)
        print(f"A: {answer}\n   ({steps} step(s))")
        if extra:    # optional check: look at the real data to see what actually happened
            want = extra[0]
            real = httpx.get(BASE_URL + f"/tickets/{want['ticket']}").json()["status"]
            ok = "PASS" if real == want["expect"] else "FAIL"
            print(f"   {ok}: ticket {want['ticket']} is '{real}' (expected '{want['expect']}')")
finally:
    server.terminate()
    server.wait(timeout=10)
