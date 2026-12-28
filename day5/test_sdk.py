"""No-key tests for sdk_agent.py: the permission policy and the safety settings. Does not start Claude Code.
    .venv/bin/python test_sdk.py"""
import asyncio
import sdk_agent as s
from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny

PASS = FAIL = 0
def check(name, ok, detail=""):
    global PASS, FAIL
    PASS += ok; FAIL += (not ok)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <-- {detail}"))

asked = []
def yes(a): asked.append(a); return True
def no(a): asked.append(a); return False

for t in sorted(s.READ):
    asked.clear(); r = s.decide(t, {}, no)
    check(f"read tool {t.split('__')[-1]} allowed without asking", isinstance(r, PermissionResultAllow) and not asked)
for t in sorted(s.WRITE):
    asked.clear(); r = s.decide(t, {"ticket_id": 1}, yes)
    check(f"write {t.split('__')[-1]}: asked, then allowed on yes", isinstance(r, PermissionResultAllow) and len(asked) == 1)
    asked.clear(); r = s.decide(t, {"ticket_id": 1}, no)
    check(f"write {t.split('__')[-1]}: denied on no, says so", isinstance(r, PermissionResultDeny) and "REJECTED" in r.message and len(asked) == 1)
for t in ("Bash", "Write", "WebFetch", "mcp__other__send_email", "mcp__triage__delete_everything"):
    asked.clear(); r = s.decide(t, {}, yes)
    check(f"unknown tool {t} denied, human not even asked", isinstance(r, PermissionResultDeny) and not asked)
asked.clear(); s.decide("mcp__triage__update_ticket_status", {"ticket_id": 2001, "status": "closed"}, yes)
check("approval shows the exact action", asked[:1] == [{"tool": "update_ticket_status", "input": {"ticket_id": 2001, "status": "closed"}}], asked)

o = s.make_options(yes, "/tmp")
check("no built-in tools", o.tools == [], o.tools)
check("own settings and hooks not loaded", o.setting_sources == [], o.setting_sources)
check("only our MCP server", o.strict_mcp_config is True and list(o.mcp_servers) == ["triage"])
check("never bypassPermissions", o.permission_mode == "default", o.permission_mode)
check("step and money caps set", o.max_turns == 10 and o.max_budget_usd == 0.25)
check("server env has no API key", "ANTHROPIC_API_KEY" not in o.mcp_servers["triage"]["env"])
check("callback goes through decide()", isinstance(asyncio.run(o.can_use_tool("Bash", {}, None)), PermissionResultDeny))

print(f"\n{PASS} passed, {FAIL} failed"); raise SystemExit(FAIL)
