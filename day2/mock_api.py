"""Fake ticketing + CRM system. Run it with:
    .venv/bin/uvicorn mock_api:app --port 8001
Everything lives in memory and resets when the server restarts.
"""
import time
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# ---- fake data ----
SUBJECTS = [
    ("Refund request for double charge", "refund"),
    ("Cannot log in after password reset", "login"),
    ("App crashes when I open reports", "crash"),
    ("Invoice shows the wrong amount", "invoice"),
    ("How do I export my data?", "export"),
]
STATUSES = ["open", "closed", "pending"]
CUSTOMERS = {
    i: {"id": i, "name": name, "plan": plan, "email": f"contact{i}@example.com"}
    for i, (name, plan) in enumerate(
        [("Acme Corp", "enterprise"), ("Bright Labs", "pro"), ("Cedar Foods", "basic"),
         ("Delta Works", "pro"), ("Echo Media", "basic"), ("Fjord Ltd", "enterprise"),
         ("Gamma Health", "pro"), ("Helix Energy", "basic")], start=1)
}

tickets = {}
failure = {"mode": "none", "fired": False}


def reset_data():
    tickets.clear()
    for n in range(60):
        subject, word = SUBJECTS[n % len(SUBJECTS)]
        tid = 2001 + n
        tickets[tid] = {
            "id": tid,
            "subject": subject,
            "keyword": word,
            "status": STATUSES[n % 3],
            "customer_id": (n % len(CUSTOMERS)) + 1,
            "body": f"Customer wrote in about: {subject.lower()}. " + "Details follow. " * 5,
            "notes": [],
        }
    # one ticket with a very long body, to test truncation
    tickets[2060]["body"] = "Long email thread. " * 600
    failure.update(mode="none", fired=False)


reset_data()


def maybe_fail():
    """Called at the start of every endpoint. Misbehaves if a failure mode is on."""
    mode = failure["mode"]
    if mode == "timeout_always":
        time.sleep(5)
    elif mode == "timeout_once" and not failure["fired"]:
        failure["fired"] = True
        time.sleep(5)
    elif mode == "error_always":
        raise HTTPException(500, "internal server error")
    elif mode == "error_once" and not failure["fired"]:
        failure["fired"] = True
        raise HTTPException(500, "internal server error")


# ---- endpoints ----
@app.get("/tickets")
def search_tickets(keyword: str = "", status: str = "", page: int = 1, page_size: int = 10):
    maybe_fail()
    found = [t for t in tickets.values()
             if (keyword.lower() in (t["subject"] + t["body"]).lower())
             and (not status or t["status"] == status)]
    start = (page - 1) * page_size
    chunk = found[start:start + page_size]
    return {
        "total": len(found), "page": page, "page_size": page_size,
        "tickets": [{"id": t["id"], "subject": t["subject"], "status": t["status"],
                     "customer_id": t["customer_id"]} for t in chunk],
    }


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int):
    maybe_fail()
    if ticket_id not in tickets:
        raise HTTPException(404, f"ticket {ticket_id} not found")
    return tickets[ticket_id]


@app.get("/customers/{customer_id}")
def get_customer(customer_id: int):
    maybe_fail()
    if customer_id not in CUSTOMERS:
        raise HTTPException(404, f"customer {customer_id} not found")
    return CUSTOMERS[customer_id]


class StatusChange(BaseModel):
    status: Literal["open", "closed", "pending"]


@app.patch("/tickets/{ticket_id}/status")
def update_status(ticket_id: int, change: StatusChange):
    maybe_fail()
    if ticket_id not in tickets:
        raise HTTPException(404, f"ticket {ticket_id} not found")
    tickets[ticket_id]["status"] = change.status
    return {"id": ticket_id, "status": change.status}


class Note(BaseModel):
    note: str


@app.post("/tickets/{ticket_id}/notes")
def add_note(ticket_id: int, body: Note):
    maybe_fail()
    if ticket_id not in tickets:
        raise HTTPException(404, f"ticket {ticket_id} not found")
    tickets[ticket_id]["notes"].append(body.note)
    return {"id": ticket_id, "notes_count": len(tickets[ticket_id]["notes"])}


# ---- control endpoints, used by the tests to switch failures on and off ----
class Mode(BaseModel):
    mode: Literal["none", "timeout_once", "timeout_always", "error_once", "error_always"]


@app.post("/admin/failure")
def set_failure(m: Mode):
    failure.update(mode=m.mode, fired=False)
    return failure


@app.post("/admin/reset")
def reset():
    reset_data()
    return {"ok": True}
