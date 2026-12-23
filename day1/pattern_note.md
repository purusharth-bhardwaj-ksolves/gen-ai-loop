# Pattern-Selection Note (Day 1)

Name: Purusharth Bhardwaj

My rule: always pick the simplest thing that works. First try one AI call. If that
isn't enough, use a fixed workflow. Only use an agent when I truly can't know the
steps in advance.

---

## Use case 1: Invoice standardisation

A finance team gets supplier invoices as PDFs in many different layouts. Each one
has to be turned into one standard format (supplier, date, line items, tax, total)
and flagged if something is missing.

- **My choice:** A fixed workflow, using prompt chaining. Step 1 pulls out the
  fields, step 2 checks them, step 3 writes the standard format. If an invoice is
  flagged, a person looks at it.
- **Why:** The steps are the same for almost every invoice, so I can write them
  down. Doing it in small steps works better than one big request, and I can check
  the result between steps. For example, if a field is missing I can stop right
  there, before it reaches the accounting system. A fixed path also gives the same
  kind of output every time, which matters for money data. Odd invoices go to a
  person instead of the AI guessing.
- **Why not something more complex:** An agent picks its own steps, so the output
  is less predictable and it costs more. Nothing here needs deciding on the fly, and
  I don't want an AI improvising with financial data.

---

## Use case 2: Support inbox

A software company gets about 500 support emails a day. Some are billing questions,
some are bug reports, some are "how do I do X" questions. Each kind needs different
handling and goes to a different team.

- **My choice:** A workflow using routing. First the AI works out what kind of
  email it is (billing, bug or how-to). Then the email goes to the handler for that
  kind. If it doesn't fit any kind, it goes to a person.
- **Why:** The kinds of email are limited and known, and each needs its own
  instructions and its own team. A separate handler for each kind works better than
  one prompt trying to do everything. The overall flow stays fixed, so results are
  consistent. Inside a handler the AI can look things up, like the customer's
  invoice before writing a reply. That's just one step using a tool. It isn't the AI
  making its own plan. With 500 emails a day, I also want the cost and behaviour to
  be predictable.
- **Why not something more complex:** An agent would make up a new plan for every
  email. That costs more at 500 a day and is harder to test. I don't need it because
  the paths are a fixed set.

---

## Use case 3: Production incident at 2 am

The website goes down at 2 am and an engineer has to find out why. The cause could
be in the logs, a recent release, the database or a third-party service. Nobody
knows in advance which one, or what to check next.

- **My choice:** One agent with read-only tools (logs, release history, database
  queries, status pages of other services). I give it some starting hints on where
  to look. If it wants to change anything, like restarting a server, a person has to
  approve it first.
- **Why:** I can't write the steps in advance. What to check next depends on what
  the last check found, so the AI has to decide as it goes. One agent is the
  simplest design that does this. I would only split it into several agents if the
  job became too big for one.
- **Why not something more complex:** A fixed workflow would only cover the
  failures I thought of ahead of time, and a website can fail in many ways. Several
  agents would add cost and extra work to coordinate, without a clear benefit.
- **What could go wrong, and my safeguard:** The agent could keep looping and run
  up the bill, state the wrong cause very confidently, or change something on the
  live system. My main safeguard is that a person must approve any action that
  changes something. On top of that, the tools are read-only for investigating, and
  there is a limit on how many steps it can take.
