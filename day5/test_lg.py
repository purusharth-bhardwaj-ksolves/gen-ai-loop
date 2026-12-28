"""No-key tests for lg_agent.py. A scripted fake model plays Claude and the Day 2 tools are replaced
by recorders, so nothing touches the network and nothing costs money.   .venv/bin/python test_lg.py"""
import types
from langgraph.checkpoint.memory import InMemorySaver
import lg_agent
import tools as day2

PASS = FAIL = 0
def check(name, ok, detail=""):
    global PASS, FAIL
    PASS += ok; FAIL += (not ok)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <-- {detail}"))

class Block:                                   # looks like an SDK content block
    def __init__(self, **d): self.d = d
    def model_dump(self, exclude_none=True): return self.d

def reply(*blocks):
    u = types.SimpleNamespace(input_tokens=100, output_tokens=20)
    return types.SimpleNamespace(content=[Block(**b) for b in blocks], usage=u)
def use(id_, name, **inp): return dict(type="tool_use", id=id_, name=name, input=inp)
def say(t): return dict(type="text", text=t)

class FakeClaude:
    def __init__(self, script): self.script, self.calls = list(script), 0; self.messages = self
    def create(self, **kw):
        self.calls += 1
        return self.script.pop(0) if self.script else reply(say("(script ended)"))

log = []                                       # every tool call that actually ran
day2.FUNCTIONS.update(
    get_ticket=lambda ticket_id: (log.append(("get_ticket", ticket_id)), {"id": ticket_id, "status": "open"})[1],
    update_ticket_status=lambda ticket_id, status: (log.append(("update", ticket_id, status)), {"id": ticket_id, "status": status})[1])
def reset(): log.clear()

seen = []
def yes(p): seen.append(p); return True
def no(p): seen.append(p); return False
def never(p): raise AssertionError("approval asked for a read-only action")

# 1 read-only: no approval at all
reset(); c = FakeClaude([reply(use("a", "get_ticket", ticket_id=5)), reply(say("Ticket 5 is open."))])
r = lg_agent.ask(c, "show ticket 5", never)
check("1 read-only runs without asking", log == [("get_ticket", 5)] and "open" in r["answer"], (log, r))

# 2 approve: the write runs, once
reset(); seen.clear()
c = FakeClaude([reply(use("a", "update_ticket_status", ticket_id=2001, status="closed")), reply(say("Closed."))])
r = lg_agent.ask(c, "close 2001", yes)
check("2 approve -> change happens exactly once", log == [("update", 2001, "closed")], log)
check("2b approval showed the exact action", seen[:1] and seen[0]["actions"] == [{"tool": "update_ticket_status", "input": {"ticket_id": 2001, "status": "closed"}}], seen)

# 3 reject: nothing changes, the model is told
reset(); seen.clear()
c = FakeClaude([reply(use("a", "update_ticket_status", ticket_id=2001, status="closed")), reply(say("Okay, not closed."))])
r = lg_agent.ask(c, "close 2001", no)
check("3 reject -> no change made", log == [], log)
check("3b model got a REJECTED result", r["answer"] == "Okay, not closed." and c.calls == 2)

# 4 the pause happens BEFORE the side effect
reset(); order = []
def ask_and_note(p): order.append(("asked", list(log))); return True
c = FakeClaude([reply(use("a", "update_ticket_status", ticket_id=7, status="closed")), reply(say("ok"))])
lg_agent.ask(c, "close 7", ask_and_note)
check("4 nothing had run when approval was asked", order == [("asked", [])], order)

# 5 mixed read + write in one turn: read must not run before approval is decided? (they run together after) 
reset(); seen.clear()
c = FakeClaude([reply(use("a", "get_ticket", ticket_id=1), use("b", "update_ticket_status", ticket_id=1, status="closed")), reply(say("done"))])
r = lg_agent.ask(c, "look and close 1", no)
check("5 mixed turn rejected: read ran, write did not", log == [("get_ticket", 1)], log)
check("5b only the write was shown for approval", seen[:1] and [a["tool"] for a in seen[0]["actions"]] == ["update_ticket_status"], seen)

# 6 step limit
reset(); c = FakeClaude([reply(use(str(i), "get_ticket", ticket_id=1)) for i in range(50)])
r = lg_agent.ask(c, "loop forever", never)
check("6 step limit stops a looping model", c.calls == lg_agent.MAX_STEPS and "step limit" in r["answer"], (c.calls, r))

# 7 two threads do not mix: pausing on one, answering on another
cp = InMemorySaver(); reset()
c = FakeClaude([reply(use("a", "update_ticket_status", ticket_id=1, status="closed"))])
g = lg_agent.build_graph(c, cp)
cfgA = {"configurable": {"thread_id": "A"}}; cfgB = {"configurable": {"thread_id": "B"}}
out = g.invoke({"messages": [{"role": "user", "content": "x"}], "steps": 0, "approved": False, "usage": []}, cfgA, version="v2")
paused = bool(out.interrupts)
try:
    g.invoke(lg_agent.Command(resume=True), cfgB, version="v2"); leaked = bool(log)
except Exception:
    leaked = bool(log)
check("7 paused on thread A; resume on thread B changes nothing", paused and not leaked, (paused, log))

# 9 fail closed: a tool nobody listed needs approval too (not silently allowed)
reset(); seen.clear(); day2.FUNCTIONS["send_email"] = lambda to: (log.append(("send_email", to)), "sent")[1]
c = FakeClaude([reply(use("a", "send_email", to="x@example.com")), reply(say("ok"))])
lg_agent.ask(c, "email them", no)
check("9 unlisted tool asks a human, and is blocked on no", len(seen) == 1 and log == [], (seen, log))
del day2.FUNCTIONS["send_email"]

# 8 usage is counted
reset(); c = FakeClaude([reply(use("a", "get_ticket", ticket_id=5)), reply(say("x"))])
r = lg_agent.ask(c, "q", never)
check("8 tokens summed over 2 model calls", r["tokens_in"] == 200 and r["tokens_out"] == 40, r)

print(f"\n{PASS} passed, {FAIL} failed"); raise SystemExit(FAIL)
