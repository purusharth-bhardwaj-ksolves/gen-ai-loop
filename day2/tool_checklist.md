# Tool-Design Checklist (Day 2)

Name: Purusharth Bhardwaj

I built an agent with 5 tools (search tickets, get ticket, get customer, update
status, add note) on a fake ticketing + CRM API, then broke the API on purpose to see
what happened. These are the rules I'd follow next time. Each one comes from
something I saw, shown in brackets as the test number.

Claude never sees my code. It only reads the tool's name, description and inputs, so
everything below is really about writing those well.

## 1. Describing the tool
- [ ] The name says what it does (`search_tickets`, not `search` or `tickets`).
- [ ] The description says what it returns and what it does NOT do. ("Returns summaries
      only. Use get_ticket for the full text.")
- [ ] Every input has a type, a short example, and is marked required only if it
      really is.
- [ ] Fixed choices use an `enum`, so Claude can't invent a value. (Test 8: status
      can only be open, closed or pending.)
- [ ] Tools that change data say "CHANGES DATA" in the description.
- [ ] For tools that change data, the description says when to ask first. ("If the
      wording doesn't clearly match a status, ask which one.") Without this line,
      Claude picked "closed" for "done" on its own. With it, Claude asked first on a
      vague request (test 8) and still acted straight away on a clear one (test 9).

## 2. Size of results
- [ ] A search returns short summaries, and a separate get tool returns the full
      detail. (Test 6.)
- [ ] Lists come in pages, with the total and a next-page marker, so Claude knows
      more exists. ("showing 1-10 of 12"). Claude then said it had only seen 10 of 12
      and offered page 2. (Test 6.)
- [ ] Long text is cut at a limit and the result says it was cut and by how much.
      Claude then told the user the text was truncated. (Test 7.)
- [ ] There is a hard cap on every result as a safety net, in case a tool forgets.

## 3. When things fail
- [ ] Temporary problems (timeouts, 500 errors) are retried by my code, with a
      timeout on every call, waiting longer each time, and a limit of 3 tries. Claude
      doesn't see them. (Test 2: one timeout, and Claude just got the answer.)
- [ ] Real errors (not found, bad input) are NOT retried. They go to Claude as a
      result marked `is_error`.
- [ ] Every error message says what went wrong and what to try. ("ticket 9999 not
      found. Check the id, or use search_tickets.") Claude then offered to search
      instead of making something up. (Test 4.)
- [ ] When the system is down, the final message tells Claude not to guess. Claude
      then told the user honestly that it couldn't look it up. (Test 3.)
- [ ] No stack traces or internal details go to Claude.
- [ ] One tool failing never crashes the loop. Everything goes through one wrapper
      that always returns a result.
- [ ] The loop has a maximum number of steps.

## 4. Several tools at once
- [ ] Every tool request gets exactly one result back, with the same id, all in one
      message.
- [ ] Results are matched by id, not by position.
- [ ] Independent calls run at the same time. (Test 5: two lookups in one step.)
- [ ] Be careful running write tools in parallel on the same thing.

## 5. Before I call a tool done
- [ ] Could a new teammate use it correctly from the description alone?
- [ ] I tried it with a missing record, a bad value, a slow response and a huge
      result.
- [ ] I checked the real data afterwards, not just what Claude said. (Test 9 checks
      that the ticket really is closed.)

## What I did not test
- Each scenario ran once. Claude can answer differently each time, so these show the
  design works, not that it always will. The eval suite on Day 7 is where I measure
  that properly.
- Claude never had to correct its own bad input after an error. The `enum` stopped
  bad values before they were sent, so that path is still untested.
- I haven't tried extended thinking, and I haven't tried structured output.
