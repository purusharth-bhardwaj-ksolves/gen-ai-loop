"""Sits between the agent and the API. Retries temporary failures, turns real
errors into clear messages for Claude, and stops huge results flooding the chat.
"""
import json
import os
import time

import httpx

BASE_URL = os.environ.get("MOCK_API_URL", "http://127.0.0.1:8001")
TIMEOUT = 2.0        # seconds to wait for the API before giving up on one try
TRIES = 3            # how many times to try a temporary failure
WAIT = 0.5           # first wait between tries, doubles each time
MAX_CHARS = 4000     # hard cap on any tool result going back to Claude


class ToolError(Exception):
    """A real error. The message is written for Claude to read."""


def call_api(method, path, **kwargs):
    last_problem = ""
    for attempt in range(TRIES):
        try:
            r = httpx.request(method, BASE_URL + path, timeout=TIMEOUT, **kwargs)
        except (httpx.TimeoutException, httpx.TransportError):
            last_problem = "the ticket system did not respond in time"
        else:
            if r.status_code < 400:
                return r.json()
            if r.status_code >= 500:                  # temporary, worth retrying
                last_problem = "the ticket system had an internal error"
            else:                                     # our fault, retrying won't help
                raise ToolError(explain_client_error(r))
        if attempt < TRIES - 1:
            time.sleep(WAIT * 2 ** attempt)
    raise ToolError(f"{last_problem}. Tried {TRIES} times. "
                    "Tell the user it is unavailable right now and do not guess the answer.")


def explain_client_error(r):
    try:
        detail = r.json().get("detail")
    except ValueError:
        detail = None
    if r.status_code == 404:
        return f"{detail}. Check the id, or use search_tickets to find the right one."
    if r.status_code == 422 and isinstance(detail, list):
        bits = []
        for d in detail:
            field = ".".join(str(x) for x in d.get("loc", []) if x != "body")
            bits.append(f"{field}: {d.get('msg')}")
        return "invalid input (" + "; ".join(bits) + "). Fix the value and try again."
    return f"request rejected ({r.status_code}): {detail}"


def run_tool(functions, name, args):
    """Runs one tool safely. Returns (text_for_claude, is_error). Never raises."""
    if name not in functions:
        return f"unknown tool '{name}'. Available: {', '.join(functions)}", True
    try:
        result = functions[name](**args)
        text, is_error = json.dumps(result), False
    except ToolError as e:
        text, is_error = str(e), True
    except TypeError as e:                            # wrong or missing arguments
        text, is_error = f"bad arguments for {name}: {e}", True
    except Exception:                                 # anything else: no stack trace for Claude
        text, is_error = f"{name} failed unexpectedly. Tell the user it could not be done.", True
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + f"...[result truncated, {len(text) - MAX_CHARS} more characters]"
    return text, is_error
