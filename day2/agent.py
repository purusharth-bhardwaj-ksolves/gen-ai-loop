"""Day 2 agent: the Day 1 loop, now with 5 ticketing tools and the error layer.
Needs the mock API running (.venv/bin/uvicorn mock_api:app --port 8001) and ANTHROPIC_API_KEY set.
    .venv/bin/python agent.py "Which open tickets are about refunds?"
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import anthropic

from error_layer import run_tool
from tools import FUNCTIONS, TOOLS

MODEL = os.environ.get("AGENT_MODEL", "claude-sonnet-5-5")
MAX_STEPS = 10

SYSTEM = (
    "You are a support assistant with access to a ticketing system. "
    "Use the tools to look things up instead of guessing. "
    "If a tool fails, read the error message and try to fix your input once. "
    "If the system is unavailable, say so honestly and do not make up data. "
    "Only change a ticket when the user asks you to."
)


def run_one(block):
    text, is_error = run_tool(FUNCTIONS, block.name, block.input)
    print(f"   -> {block.name}({block.input})")
    print(f"      {'ERROR: ' if is_error else ''}{text[:150]}{'...' if len(text) > 150 else ''}")
    return {"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": is_error}


def run_agent(client, question):
    messages = [{"role": "user", "content": question}]
    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(
            model=MODEL, max_tokens=1024, system=SYSTEM, tools=TOOLS, messages=messages
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text"), step

        calls = [b for b in response.content if b.type == "tool_use"]
        print(f"step {step}: {len(calls)} tool call(s)")
        with ThreadPoolExecutor() as pool:           # run independent calls at the same time
            results = list(pool.map(run_one, calls))  # map keeps the original order
        messages.append({"role": "user", "content": results})
    return "gave up, too many steps", MAX_STEPS


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("no ANTHROPIC_API_KEY set")
    question = " ".join(sys.argv[1:]) or "Which open tickets are about refunds?"
    print("Q:", question)
    answer, steps = run_agent(anthropic.Anthropic(), question)
    print("A:", answer)
    print(f"(finished in {steps} step(s))")
