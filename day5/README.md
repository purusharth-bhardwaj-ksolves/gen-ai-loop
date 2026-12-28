# Day 5: the same support agent in LangGraph and the Claude Agent SDK

On Day 2 I built a support agent that looks up tickets. This time I rebuilt it twice, once in LangGraph and once in the Claude Agent SDK, so I could compare them. Both versions have the same rule: looking things up is free, but anything that changes a ticket (closing it, adding a note) stops and waits for a person to say yes or no.

## What's in this folder
- `lg_agent.py` is the LangGraph version. It's a small graph with three steps: ask Claude, ask a human, run the tools. The pause is done with `interrupt()`.
- `sdk_agent.py` is the Claude Agent SDK version. It gets its tools from the Day 3 MCP server, and one short function, `decide()`, holds the approval rule.
- `test_lg.py` and `test_sdk.py` are tests that don't need a key or the internet.
- `framework_matrix.md` is the comparison, with the numbers I measured and a list of what I didn't test.

## How to run it
This folder has its own virtual environment, so Days 1 to 4 aren't affected:

    python3 -m venv .venv
    .venv/bin/pip install langgraph==1.3.6 claude-agent-sdk==0.2.205 anthropic httpx

The tests need nothing else:

    .venv/bin/python test_lg.py
    .venv/bin/python test_sdk.py

For a real run, start the fake ticket API first (from `../day2`: `../.venv/bin/python -m uvicorn mock_api:app --port 8001`) and set your own API key in the terminal. Then:

    .venv/bin/python lg_agent.py "Close ticket 2001."
    .venv/bin/python sdk_agent.py "Close ticket 2031."

Type `y` or `n` when it asks. The fake API keeps its changes in memory, so use a different ticket each time or restart it.

## What I took away from it
- The pause has to come before the change. LangGraph starts the paused step again from its first line when you resume, so anything done before the pause happens twice. When I tested this on purpose, a ticket update ran three times.
- Make a list of what is allowed, not what is forbidden. My first LangGraph version listed the write tools, and one typo in that list would have let a change through without asking. Now it lists the safe read tools, so anything not on the list asks first.
- The Agent SDK picks up your own Claude Code settings and hooks unless you turn that off with `setting_sources=[]`. I also gave it no built-in tools and only one tool server.
- The approval step is a second layer. The Day 3 server still enforces its own rules.

## What I ran with the real model
Six runs, each once: a read-only question, an approved close and a rejected close, for both frameworks. After each run I checked the ticket, and it was in the right state every time.

## What I didn't do
The list is at the bottom of `framework_matrix.md`. The main gaps are a pause that survives a restart, and the OpenAI Agents SDK (I have no OpenAI key, so I only read about it).
