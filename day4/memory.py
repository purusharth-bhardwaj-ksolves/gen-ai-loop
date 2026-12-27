"""Long-term memory per customer, in one SQLite file. The agent can only PROPOSE a fact.
A person approves it, and only approved facts are ever loaded back into a prompt.
Commands:  python memory.py list | approve ID | delete ID
"""
import os
import sqlite3
import sys
import time
from pathlib import Path

DB = Path(os.environ.get("TRIAGE_MEMORY_DB", Path(__file__).resolve().parent / "memory.db"))


def _db():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS facts (
        id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, fact TEXT NOT NULL,
        source TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created TEXT NOT NULL)""")
    return conn


def propose(customer_id, fact, source):
    with _db() as c:
        cur = c.execute("INSERT INTO facts (customer_id, fact, source, created) VALUES (?,?,?,?)",
                        (int(customer_id), fact[:300], source[:100], time.strftime("%Y-%m-%d %H:%M:%S")))
        return cur.lastrowid


def approved(customer_id):
    """Only approved facts, only for this customer."""
    with _db() as c:
        rows = c.execute("SELECT fact, source FROM facts WHERE customer_id=? AND status='approved' ORDER BY id",
                         (int(customer_id),)).fetchall()
    return [{"fact": f, "source": s} for f, s in rows]


def approve(fact_id):
    with _db() as c:
        return c.execute("UPDATE facts SET status='approved' WHERE id=?", (fact_id,)).rowcount == 1


def delete(fact_id):
    with _db() as c:
        return c.execute("DELETE FROM facts WHERE id=?", (fact_id,)).rowcount == 1


def list_all():
    with _db() as c:
        return c.execute("SELECT id, customer_id, status, fact, source FROM facts ORDER BY id").fetchall()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for row in list_all():
            print(row)
    elif cmd in ("approve", "delete") and len(sys.argv) == 3:
        print("done" if {"approve": approve, "delete": delete}[cmd](int(sys.argv[2])) else "no such id")
    else:
        sys.exit("usage: memory.py list | approve ID | delete ID")
