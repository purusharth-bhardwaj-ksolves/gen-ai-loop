"""Runs the same questions with prompt caching OFF and then ON, and writes the cost/latency table.
Needs ANTHROPIC_API_KEY. It makes about 2 x N real calls, so it costs a few cents.
    ../.venv/bin/python measure_cost.py [N questions, default 5]
"""
import json
import os
import sys
import time

import anthropic

from kb_search import HERE
from rag_agent import MODEL, run_agent

# $ per million tokens for Sonnet 5.5, from the API docs when this was written. Check before quoting.
PRICE = {"input": 2.00, "output": 10.00, "cache_write": 2.50, "cache_read": 0.10}


def dollars(u):
    return sum(u[k] * PRICE[k] for k in PRICE) / 1_000_000


def run_mode(claude, questions, cache):
    rows = []
    for q in questions:
        start = time.time()
        out = run_agent(claude, q, cache=cache)
        rows.append({"q": q, "secs": time.time() - start, "steps": out["steps"], "ok": out["verified"], **out["usage"]})
        print(f"  cache {str(cache or 'off'):6} {q[:50]:50} {rows[-1]['secs']:.1f}s")
    return rows


def table(title, rows):
    lines = [f"### {title}", "", "| Question | Steps | Uncached in | Cache write | Cache read | Out | Cost ($) | Time (s) |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['q'][:45]} | {r['steps']} | {r['input']} | {r['cache_write']} | {r['cache_read']} | "
                     f"{r['output']} | {dollars(r):.4f} | {r['secs']:.1f} |")
    tot = {k: sum(r[k] for r in rows) for k in ("input", "output", "cache_write", "cache_read", "secs", "steps")}
    lines.append(f"| **Total** | {tot['steps']} | {tot['input']} | {tot['cache_write']} | {tot['cache_read']} | "
                 f"{tot['output']} | **{dollars(tot):.4f}** | **{tot['secs']:.1f}** |")
    return "\n".join(lines), tot


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    questions = [q["question"] for q in json.load(open(HERE / "questions.json"))[:n]]
    claude = anthropic.Anthropic()
    print(f"model {MODEL}, {n} questions")
    modes = [("Caching OFF", False), ("Caching AUTO (top-level marker)", "auto"),
             ("Caching PREFIX (marker after the system prompt)", "prefix")]
    results, out = [], [f"Model: {MODEL}. Prices per million tokens: {PRICE}.", ""]
    for title, mode in modes:
        text, tot = table(title, run_mode(claude, questions, mode))
        results.append((title, tot))
        out += [text, ""]
    base = dollars(results[0][1])
    out.append("| Mode | Cost ($) | vs OFF | Total time (s) |\n|---|---|---|---|")
    for title, tot in results:
        c = dollars(tot)
        out.append(f"| {title} | {c:.4f} | {100 * (1 - c / base):+.0f}% saved | {tot['secs']:.1f} |")
    out += ["", "Caveat: each mode is a separate agent run. Claude may take a different number of steps each time,",
            "so costs differ a little for that reason too, and time is rough. Run it again within 5 minutes and the",
            "first PREFIX question may read a cache left by the last run, which changes its numbers."]
    (HERE / "cost_table.md").write_text("\n".join(out) + "\n")
    print("\n" + "\n".join(out[-8:]) + "\nwritten to day4/cost_table.md")


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("no ANTHROPIC_API_KEY set")
    main()
