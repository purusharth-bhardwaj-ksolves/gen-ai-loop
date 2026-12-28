"""Day 5, version B: the support agent as a LangGraph graph, with a human approval step before any change.
Same tools and error layer as Day 2. Needs ANTHROPIC_API_KEY and the mock API running (see ../day2).
    .venv/bin/python lg_agent.py "Close ticket 2001."
"""
import operator
import os
import sys
from pathlib import Path
from typing import Annotated

import anthropic
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from typing_extensions import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "day2"))
from error_layer import run_tool          # noqa: E402
import tools as day2                      # noqa: E402

MODEL = os.environ.get("AGENT_MODEL", "claude-sonnet-5-5")
MAX_STEPS = 10
READ_TOOLS = {"search_tickets", "get_ticket", "get_customer"}   # only these run freely; anything else needs a human yes
SYSTEM = ("You are a support assistant with access to a ticketing system. Use the tools to look things up "
          "instead of guessing. If a tool fails, read the error and try to fix your input once. If the system "
          "is unavailable, say so and do not make up data. Only change a ticket when the user asks you to.")


class State(TypedDict):
    messages: Annotated[list, operator.add]     # new messages are appended, not replaced
    steps: int
    approved: bool
    usage: Annotated[list, operator.add]


def tool_calls(state):
    return [b for b in state["messages"][-1]["content"] if b["type"] == "tool_use"]


def build_graph(claude, checkpointer):
    def call_model(state):
        r = claude.messages.create(model=MODEL, max_tokens=1024, system=SYSTEM, tools=day2.TOOLS,
                                   messages=state["messages"])
        return {"messages": [{"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]}],
                "steps": state["steps"] + 1,
                "usage": [{"in": r.usage.input_tokens, "out": r.usage.output_tokens}]}

    def route(state):                                          # the old "if stop_reason == tool_use"
        return "approve" if tool_calls(state) and state["steps"] < MAX_STEPS else END

    def approve(state):
        """Only pauses. Nothing happens here before the pause, because this node restarts on resume."""
        writes = [{"tool": c["name"], "input": c["input"]} for c in tool_calls(state) if c["name"] not in READ_TOOLS]
        return {"approved": bool(interrupt({"actions": writes})) if writes else True}

    def run_tools(state):
        results = []
        for c in tool_calls(state):                            # runs exactly what was shown for approval
            if c["name"] not in READ_TOOLS and not state["approved"]:
                text, err = "REJECTED by the human reviewer. Nothing was changed.", True
            else:
                text, err = run_tool(day2.FUNCTIONS, c["name"], c["input"])
            results.append({"type": "tool_result", "tool_use_id": c["id"], "content": text, "is_error": err})
        return {"messages": [{"role": "user", "content": results}]}

    g = StateGraph(State)
    g.add_node("call_model", call_model).add_node("approve", approve).add_node("run_tools", run_tools)
    g.add_edge(START, "call_model").add_conditional_edges("call_model", route)
    g.add_edge("approve", "run_tools").add_edge("run_tools", "call_model")
    return g.compile(checkpointer=checkpointer)


def ask(claude, question, approve_fn, thread_id="run-1", checkpointer=None):
    graph = build_graph(claude, checkpointer or InMemorySaver())
    cfg = {"configurable": {"thread_id": thread_id}}           # one thread per ticket or conversation
    out = graph.invoke({"messages": [{"role": "user", "content": question}], "steps": 0, "approved": False,
                        "usage": []}, cfg, version="v2")
    while out.interrupts:                                      # paused: show the exact action, wait for a person
        out = graph.invoke(Command(resume=approve_fn(out.interrupts[0].value)), cfg, version="v2")
    state, last = out.value, out.value["messages"][-1]
    text = "".join(b["text"] for b in last["content"] if b["type"] == "text") if last["role"] == "assistant" else ""
    return {"answer": text or "stopped at the step limit", "steps": state["steps"],
            "tokens_in": sum(u["in"] for u in state["usage"]), "tokens_out": sum(u["out"] for u in state["usage"])}


def ask_in_terminal(payload):
    for a in payload["actions"]:
        print(f"   APPROVAL NEEDED: {a['tool']} {a['input']}")
    return input("   Approve? [y/N] ").strip().lower() == "y"


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("no ANTHROPIC_API_KEY set")
    q = " ".join(sys.argv[1:]) or "Which open tickets are about refunds?"
    print("Q:", q)
    r = ask(anthropic.Anthropic(), q, ask_in_terminal)
    print("A:", r["answer"], f"\n({r['steps']} model calls, {r['tokens_in']} tokens in, {r['tokens_out']} out)")
