# Day 5: LangGraph vs Claude Agent SDK

The job was the same for both: take the Day 2 support agent and add a human yes or no before it changes a ticket. Reading tickets never asks. Anything else does. I used the same model (`claude-sonnet-5-5`) and the same fake data for both.

Versions: langgraph 1.3.6, claude-agent-sdk 0.2.205. The OpenAI Agents SDK (0.30.0) column comes from its docs only, because I didn't build it.

## The comparison

| | Plain loop (Day 2) | LangGraph | Claude Agent SDK | OpenAI Agents SDK |
|---|---|---|---|---|
| Lines of code (no blanks, comments or docstrings) | 43, but it has no approval step, so it isn't a fair comparison | 74 | 59 | not built |
| How the approval works | none | a graph step calls `interrupt()`, and I answer with `Command(resume=...)` | a `can_use_tool` function answers while the run waits | not built. The docs describe guardrails that stop a run, but I didn't find a pause for a person on the pages I read |
| Does a pause survive a restart? | n/a | it's built for that (checkpointer plus `thread_id`), but I only used the in-memory one, so I didn't test it | the answer happens inside a running process. I didn't test whether it can survive a restart | n/a |
| What I could see after a run | the message list | every step is saved. One approve run gave 6 saved checkpoints, and while it was paused I could read exactly what it was waiting for | the stream of messages, plus cost and number of turns. I didn't try hooks or replay | n/a |
| Memory used (Python process) | not measured | 127 to 129 MB | 169 MB, plus a separate bundled Claude Code program that I didn't measure | n/a |
| Install size | small | the folder with both libraries is 483 MB | the bundled program alone is 312 MB of that | n/a |
| Cost of one simple run | n/a | about $0.006 to $0.008 (worked out from token counts) | $0.003 to $0.008 (the SDK reports it) | n/a |
| Time for the read-only question | n/a | 5.1 seconds | 7.9 seconds | n/a |
| Testing without a real model | a fake client (Day 2) | easy. A scripted fake client and tool recorders. 12 tests | only the rules and settings. A real run needs the bundled program and a key. 20 tests, but they don't cover a full conversation | n/a |
| Safe by default? | up to me | not at first. My first version listed the writes, so a typo let one through without asking. I flipped it to list the free reads | yes. A tool that isn't listed is simply "not available". But I had to switch off its settings loading myself | tracing is on by default and goes to OpenAI (docs) |
| What leaves the machine | nothing | I didn't check | it reads my Claude Code settings and hooks unless I set `setting_sources=[]`. My claude.ai connectors weren't loaded in the runs, since the key was set | traces, including inputs and outputs, go to OpenAI unless turned off (docs) |
| New ideas I had to learn (my own rough count) | 0 | about 8: state, reducer, node, edge, conditional edge, checkpointer with `thread_id`, `interrupt` and `Command`, `version="v2"` | about 9: options, client, `can_use_tool` and its results, `tools=[]`, `setting_sources`, `strict_mcp_config`, MCP server config, permission mode, message types | not built |
| Version | n/a | 1.x | 0.x, so names may change | 0.x |
| Tied to one model vendor? | no | no | Claude only | OpenAI by default, with adapters (docs) |

## The planted bug
I took one write tool off the list that decides what needs approval, in both agents.

In LangGraph's first version the write went through with no question at all. My tests caught it, but only because I had written a test for "the human was asked". In the SDK the same mistake made the tool "not available", so the agent couldn't close tickets. That's annoying but safe.

So I changed LangGraph to list the reads that run freely. Now a typo there just means one extra question. Test 9 covers it.

I also tried a second trap on purpose: doing the change before the pause. Because the step restarts when resumed, the update ran three times. The tests fail if that gets reintroduced.

One honest note: I planted and found these bugs myself, so I can't give a fair "how long did it take to find" number. What I can say is what each framework showed me.

## What I'd pick for the capstone (support triage)
LangGraph, for the orchestrator and the approval gate. My reasons:
1. The capstone gate might wait a long time for a person, and LangGraph is built to save its state and carry on later.
2. Every step is saved, so it's easier to audit and debug.
3. It's lighter and not tied to one model company.
4. It's easy to test with a fake model.

The Claude Agent SDK was shorter (59 lines against 74) and fails closed by default. It would suit a case where the approval happens live in front of the user, or where Claude Code's own file and shell tools are needed.

I'd change my mind if a client needs those built-in tools, if a test showed the SDK can hold a pending approval across a restart, or if the team doesn't want to learn graph concepts.

## What I didn't test
- A pause that survives a restart, in either one (I never tried the SQLite checkpointer).
- How much memory the bundled Claude Code program uses at its peak.
- Hooks and session replay in the Agent SDK.
- An approval that waits for hours.
- The OpenAI Agents SDK. I have no key, so this is docs only, and I read some pages only as summaries.
- Whether the model can be tricked by a bad ticket (prompt injection). That's Day 8.
- Every real scenario ran once, so the cost and time numbers are single readings.
- The line counts leave out the tools themselves. LangGraph reuses `day2/tools.py`, and the SDK version reuses the Day 3 server (about 100 lines).
