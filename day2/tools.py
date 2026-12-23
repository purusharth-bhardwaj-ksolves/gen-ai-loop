"""The five tools. Each has a function (what runs) and a schema (what Claude reads)."""
from error_layer import call_api

BODY_LIMIT = 1500


def search_tickets(keyword, status=None, page=1):
    params = {"keyword": keyword, "page": page, "page_size": 10}
    if status:
        params["status"] = status
    data = call_api("GET", "/tickets", params=params)
    first = (data["page"] - 1) * data["page_size"] + 1
    last = first + len(data["tickets"]) - 1
    data["showing"] = f"{first}-{last} of {data['total']}" if data["tickets"] else f"0 of {data['total']}"
    if last < data["total"]:
        data["next_page"] = data["page"] + 1
    return data


def get_ticket(ticket_id):
    t = call_api("GET", f"/tickets/{ticket_id}")
    if len(t["body"]) > BODY_LIMIT:
        extra = len(t["body"]) - BODY_LIMIT
        t["body"] = t["body"][:BODY_LIMIT] + f"...[truncated, {extra} more characters]"
    return t


def get_customer(customer_id):
    return call_api("GET", f"/customers/{customer_id}")


def update_ticket_status(ticket_id, status):
    return call_api("PATCH", f"/tickets/{ticket_id}/status", json={"status": status})


def add_ticket_note(ticket_id, note):
    return call_api("POST", f"/tickets/{ticket_id}/notes", json={"note": note[:500]})


FUNCTIONS = {
    "search_tickets": search_tickets,
    "get_ticket": get_ticket,
    "get_customer": get_customer,
    "update_ticket_status": update_ticket_status,
    "add_ticket_note": add_ticket_note,
}

TOOLS = [
    {
        "name": "search_tickets",
        "description": "Search support tickets by keyword in the subject or body. Returns up to 10 "
                       "matches per page with id, subject, status and customer_id only (not the full "
                       "text), plus the total count. If next_page is present, more results exist. "
                       "Use get_ticket to read one ticket in full. Does not change anything.",
        "input_schema": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "word to look for, e.g. 'refund'"},
                "status": {"type": "string", "enum": ["open", "closed", "pending"],
                           "description": "optional: only tickets with this status"},
                "page": {"type": "integer", "description": "page number, starts at 1"},
            },
            "required": ["keyword"],
        },
    },
    {
        "name": "get_ticket",
        "description": "Get the full details of ONE ticket: subject, status, customer_id, body and "
                       "notes. Very long bodies are cut and marked as truncated. Does not change anything.",
        "input_schema": {
            "type": "object",
            "properties": {"ticket_id": {"type": "integer", "description": "ticket id, e.g. 2041"}},
            "required": ["ticket_id"],
        },
    },
    {
        "name": "get_customer",
        "description": "Get a customer's name, plan (basic, pro or enterprise) and email. Use the "
                       "customer_id from a ticket. Does not change anything.",
        "input_schema": {
            "type": "object",
            "properties": {"customer_id": {"type": "integer", "description": "customer id, e.g. 3"}},
            "required": ["customer_id"],
        },
    },
    {
        "name": "update_ticket_status",
        "description": "CHANGES DATA. Set the status of one ticket to open, closed or pending. Only "
                       "use this when the user has asked for the status to change. If the user's "
                       "wording doesn't clearly match one of these statuses, ask them which they "
                       "mean before changing anything.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticket_id": {"type": "integer", "description": "ticket id, e.g. 2041"},
                "status": {"type": "string", "enum": ["open", "closed", "pending"]},
            },
            "required": ["ticket_id", "status"],
        },
    },
    {
        "name": "add_ticket_note",
        "description": "CHANGES DATA. Add an internal note (max 500 characters) to one ticket. Only "
                       "use this when the user has asked for a note to be added.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticket_id": {"type": "integer", "description": "ticket id, e.g. 2041"},
                "note": {"type": "string", "description": "the note text"},
            },
            "required": ["ticket_id", "note"],
        },
    },
]
