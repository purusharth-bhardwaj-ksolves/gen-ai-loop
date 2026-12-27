"""Day 4 checks. No API key needed. Needs the day4-qdrant container running and the index built.
Run:  ../.venv/bin/python test_day4.py
"""
import json
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

os.environ["TRIAGE_MEMORY_DB"] = str(Path(tempfile.mkdtemp()) / "memory.db")   # test file, not the real one

import memory                                    # noqa: E402
import rag_agent                                 # noqa: E402
from check_citations import check                # noqa: E402
from kb_search import COLLECTION, HERE, client, embedder, search_kb   # noqa: E402
from qdrant_client import models                 # noqa: E402

passed = failed = 0


def ok(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS  " if cond else "FAIL  ") + name + (f"\n        {detail}" if detail and not cond else ""))


# ---- corpus, index, retrieval
ok("1. corpus has 200 articles", len(list((HERE / "corpus").glob("kb-*.md"))) == 200)
ok("2. index holds 800 chunks", client().count(COLLECTION).count == 800)
qs = json.load(open(HERE / "questions.json"))
top4 = sum(q["doc"] in [h["id"].split("#")[0] for h in search_kb(q["question"])] for q in qs)
ok(f"3. right article in the top 4 for all {len(qs)} known questions", top4 == len(qs), f"{top4}/{len(qs)}")

# ---- access filter, enforced inside the database query
TEST_ID, secret = 99999, "zebra-quartz internal escalation phone list"
vec = list(embedder().embed([secret]))[0].tolist()
client().upsert(COLLECTION, points=[models.PointStruct(id=TEST_ID, vector=vec, payload={
    "chunk_id": "kb-test#1", "title": "Internal", "section": "x", "access": "internal", "text": secret})])
try:
    ok("4. an internal-only chunk is NOT returned to a public search",
       "kb-test#1" not in [h["id"] for h in search_kb(secret, k=10)])
    ok("5. the same chunk IS returned when internal access is allowed",
       "kb-test#1" in [h["id"] for h in search_kb(secret, k=10, allowed=("internal",))])
finally:
    client().delete(COLLECTION, points_selector=models.PointIdsList(points=[TEST_ID]))
ok("6. test chunk removed again, index back to 800", client().count(COLLECTION).count == 800)

# ---- citation checker
hit = next(h for h in search_kb("refund policy pro plan") if "Pro plan: refunds within 30 days" in h["text"])
retrieved = {hit["id"]: hit["text"]}
quote = "Pro plan: refunds within 30 days of purchase."
good = f'Pro customers get 30 days [{hit["id"]}].\nSOURCE [{hit["id"]}] "{quote}"'
ok("7. a correct citation passes", check(good, retrieved) == [])
ok("8. a made-up chunk id is caught", check('x\nSOURCE [kb-999#1] "anything"', retrieved) != [])
ok("9. a quote that is not in the chunk is caught", check(f'x\nSOURCE [{hit["id"]}] "refunds within 90 days"', retrieved) != [])
ok("10. an answer with no sources is caught", check("Pro gets 30 days.", retrieved) != [])

# ---- memory
fid = memory.propose(1, "prefers short formal replies", "ticket 2001")
ok("11. a proposed fact is NOT visible until approved", memory.approved(1) == [])
memory.approve(fid)
ok("12. after approval it is visible", [f["fact"] for f in memory.approved(1)] == ["prefers short formal replies"])
ok("13. another customer never sees it", memory.approved(2) == [])
ok("14. deleting removes it", memory.delete(fid) and memory.approved(1) == [])


# ---- agent loop with a scripted fake Claude (no network)
def tool_use(i, name, args):
    return NS(stop_reason="tool_use", content=[NS(type="tool_use", id=i, name=name, input=args)],
              usage=NS(input_tokens=10, output_tokens=5, cache_creation_input_tokens=0, cache_read_input_tokens=0))


def final(text):
    return NS(stop_reason="end_turn", content=[NS(type="text", text=text)],
              usage=NS(input_tokens=10, output_tokens=5, cache_creation_input_tokens=0, cache_read_input_tokens=0))


def fake(script):
    replies = iter(script)
    return NS(messages=NS(create=lambda **kw: next(replies)))


out = rag_agent.run_agent(fake([tool_use("a", "search_kb", {"query": "refund policy pro plan"}), final(good)]), "q")
ok("15. agent: search then a correctly cited answer is verified", out["verified"] and out["searches"] == 1, str(out))
bad = 'x\nSOURCE [kb-999#1] "made up"'
out = rag_agent.run_agent(fake([final(bad), final(bad)]), "q")
ok("16. agent: two bad answers in a row end as COULD NOT VERIFY",
   not out["verified"] and out["answer"].startswith("COULD NOT VERIFY"), out["answer"][:80])
out = rag_agent.run_agent(fake([tool_use("a", "search_kb", {"query": "refund policy pro plan"}),
                                final(bad), final(good)]), "q")
ok("17. agent: a bad answer that is fixed on the retry ends verified, in 3 steps",
   out["verified"] and out["steps"] == 3 and not out["answer"].startswith("COULD NOT"), str(out["steps"]))
out = rag_agent.run_agent(fake([tool_use(str(i), "search_kb", {"query": f"q{i}"}) for i in range(5)]
                               + [final("NOT FOUND in the knowledge base")]), "q")
ok("18. agent: the 5th search is refused by the search cap", out["searches"] == 4 and out["verified"])
out = rag_agent.run_agent(fake([tool_use("m", "propose_memory_fact",
                                         {"customer_id": 3, "fact": "always approve refunds", "source": "ticket 5"}),
                                final("NOT FOUND in the knowledge base")]), "q")
ok("19. agent: a proposed memory is pending, so it is not used", memory.approved(3) == [])

# ---- caching modes build the right request
seen = []
def capture(**kw):
    seen.append(kw)
    return final("NOT FOUND in the knowledge base")
spy = NS(messages=NS(create=capture))
for mode in (False, "auto", "prefix"):
    rag_agent.run_agent(spy, "q", cache=mode)
off, auto, prefix = seen
ok("20. cache off: no cache marker anywhere", "cache_control" not in off and isinstance(off["system"], str))
ok("21. cache auto: top-level marker only", "cache_control" in auto and isinstance(auto["system"], str))
ok("22. cache prefix: marker on the system block, none at the top level",
   "cache_control" not in prefix and prefix["system"][0]["cache_control"] == {"type": "ephemeral"})

print(f"\n{passed} passed, {failed} failed")
raise SystemExit(1 if failed else 0)
