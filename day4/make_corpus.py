"""Writes 200 fake help-centre articles for a made-up product called Lumen, plus questions.json
(questions with known answers, used to check retrieval). Fake data only. Same output every run.
Run:  ../.venv/bin/python make_corpus.py
"""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "corpus"

# area -> (unit used for limits, team that gets escalations, 20 features)
AREAS = {
    "billing": ("month", "billing team", [
        "invoice download", "payment methods", "failed payments", "refund requests", "plan upgrade",
        "plan downgrade", "tax details", "currency settings", "credit notes", "billing contacts",
        "annual billing", "usage overage", "trial conversion", "cancellations", "duplicate charge",
        "receipt resend", "purchase orders", "billing email change", "discount codes", "payment retry"]),
    "accounts": ("day", "identity team", [
        "password reset", "two-factor setup", "email change", "account merge", "user invitations",
        "role permissions", "single sign-on", "session timeout", "account lockout", "profile photo",
        "username change", "team workspaces", "guest access", "account deletion", "login history",
        "backup codes", "device trust", "admin transfer", "seat licences", "domain verification"]),
    "security": ("week", "security team", [
        "audit logs", "ip allow lists", "api key rotation", "data encryption", "breach reporting",
        "vulnerability disclosure", "access reviews", "password policy", "security questionnaires",
        "session revocation", "data residency", "retention rules", "service accounts", "token expiry",
        "suspicious logins", "compliance reports", "penetration testing", "secret scanning",
        "export controls", "privacy requests"]),
    "api": ("hour", "platform team", [
        "rate limits", "webhook retries", "pagination", "api versioning", "sandbox access",
        "bulk import", "error codes", "idempotency keys", "sdk downloads", "oauth scopes",
        "batch requests", "request timeouts", "payload size", "filtering results", "sorting results",
        "api changelog", "webhook signing", "usage dashboard", "deprecation notices", "test tokens"]),
    "integrations": ("month", "integrations team", [
        "slack connector", "calendar sync", "crm connector", "zapier triggers", "email forwarding",
        "sso providers", "data warehouse export", "chat widget", "mobile push", "sms alerts",
        "storage connector", "ticket sync", "custom webhooks", "csv connector", "analytics connector",
        "payment gateway", "directory sync", "status page feed", "browser extension", "plugin store"]),
    "data": ("day", "data team", [
        "data export", "data import", "backup schedule", "restore requests", "storage quota",
        "file uploads", "attachment size", "archive rules", "bulk delete", "duplicate detection",
        "field mapping", "custom fields", "saved views", "report scheduling", "dashboard sharing",
        "data cleanup", "version history", "recycle bin", "search indexing", "audit exports"]),
    "outages": ("incident", "on-call engineers", [
        "status page", "degraded performance", "login outage", "api outage", "email delays",
        "scheduled maintenance", "incident updates", "service credits", "regional failover",
        "data recovery", "webhook delays", "dashboard errors", "import failures", "slow search",
        "mobile app outage", "sync delays", "upload failures", "report timeouts", "post-incident review",
        "outage notifications"]),
    "onboarding": ("week", "customer success team", [
        "first login", "workspace setup", "inviting teammates", "importing contacts", "template gallery",
        "training sessions", "sandbox tour", "admin checklist", "go-live review", "data migration help",
        "custom branding", "welcome emails", "role planning", "pilot programs", "success plans",
        "kickoff calls", "setup webinars", "knowledge base tour", "mobile setup", "support contacts"]),
    "notifications": ("day", "messaging team", [
        "email alerts", "digest emails", "push settings", "quiet hours", "alert rules",
        "escalation alerts", "mention notifications", "sms limits", "unsubscribe links", "bounce handling",
        "notification templates", "channel routing", "delivery reports", "alert muting", "reminder emails",
        "webhook alerts", "priority flags", "snooze options", "team broadcasts", "language settings"]),
    "reports": ("month", "analytics team", [
        "usage report", "ticket volume report", "response time report", "satisfaction survey",
        "export to csv", "scheduled reports", "custom charts", "team performance", "sla report",
        "trend analysis", "tag reports", "agent workload", "backlog report", "first reply time",
        "resolution time", "reopened tickets", "channel breakdown", "report permissions",
        "dashboard filters", "report retention"]),
}
STEPS = ["Check the status page first for any known issue.", "Sign out and sign in again, then retry.",
         "Clear the browser cache or try a private window.", "Confirm the setting is turned on for your workspace.",
         "Make sure your plan includes this feature (see the limits above).",
         "Ask a workspace admin to confirm your role allows it.", "Retry after five minutes in case of a short delay.",
         "Check that the details you entered match your account records."]


def article(n, area, feature, rng):
    unit, team, _ = AREAS[area]
    base = rng.randint(3, 30)
    limits = {"basic": base, "pro": base * 3, "enterprise": "custom"}
    title = feature.title()
    lines = [f"# {title}", "", f"category: {area}", "", "## Overview", "",
             f"This article explains {feature} in Lumen. It is part of the {area} area and is "
             f"handled by the {team}. Workspace admins can change it, other users can only view it.", ""]
    if feature == "refund requests":
        lines += ["## Limits by plan", "", "- Basic plan: refunds within 14 days of purchase.",
                  "- Pro plan: refunds within 30 days of purchase.",
                  "- Enterprise plan: refunds are handled by the account manager, not support.",
                  "- A refund is only approved by a human agent. Support never promises one in a first reply.", ""]
    else:
        lines += ["## Limits by plan", "", f"- Basic plan: {limits['basic']} per {unit}.",
                  f"- Pro plan: {limits['pro']} per {unit}.", "- Enterprise plan: custom, agreed in the contract.", ""]
    lines += ["## Troubleshooting", ""] + [f"{i}. {s}" for i, s in enumerate(rng.sample(STEPS, 3), 1)]
    lines += ["", "## When to escalate", "",
              f"Send the ticket to the {team} if the steps above do not help, and add a note with what was tried.", ""]
    return f"kb-{n:03d}", title, area, unit, limits, "\n".join(lines)


def main():
    OUT.mkdir(exist_ok=True)
    questions, n = [], 0
    for area, (unit, team, features) in AREAS.items():
        for feature in features:
            n += 1
            doc_id, title, _, unit, limits, text = article(n, area, feature, random.Random(n))
            (OUT / f"{doc_id}.md").write_text(text)
            if n % 20 == 3 and feature != "refund requests":     # a spread of questions with known answers
                questions.append({"question": f"What is the Pro plan limit for {feature}?",
                                  "expected": f"{limits['pro']} per {unit}", "doc": doc_id})
    questions.append({"question": "How many days does a Pro plan customer have to ask for a refund?",
                      "expected": "30 days", "doc": "kb-004"})
    (HERE / "questions.json").write_text(json.dumps(questions, indent=2))
    print(f"wrote {n} articles to {OUT.name}/ and {len(questions)} questions to questions.json")


if __name__ == "__main__":
    main()
