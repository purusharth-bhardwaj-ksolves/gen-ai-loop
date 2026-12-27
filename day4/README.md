# Day 4: a RAG agent over a 200-article knowledge base

The agent answers support questions from a help-article knowledge base and has to back every
answer with a quote. Code checks the quotes, so a made-up source gets caught. It only drafts,
a person approves. Everything runs on my machine except the calls to Claude. All data is fake.

## How it fits together

```
make_corpus.py -> corpus/ (200 articles)     questions.json (11 questions with known answers)
index_kb.py    -> splits into 800 chunks, embeds them (fastembed, bge-small, on the CPU),
                  stores them in Qdrant (a Docker container, localhost only)
kb_search.py   -> search_kb(): finds the closest chunks. The access filter is in the database query.
rag_agent.py   -> the agent loop: rewrite the query, search (max 4), look up the customer, answer
check_citations.py -> free checks on the SOURCE lines (is the id real, is the quote in the chunk?)
memory.py      -> facts about a customer in SQLite. The agent can only propose, a person approves.
measure_cost.py-> same questions with prompt caching off and on -> cost_table.md
```

## Run it

```
docker run -d --name day4-qdrant --memory 512m -p 127.0.0.1:6333:6333 \
  -v day4-qdrant-data:/qdrant/storage qdrant/qdrant:latest
cd day4
../.venv/bin/python make_corpus.py
../.venv/bin/python index_kb.py            # about 25 seconds, the first run downloads a 65 MB model
../.venv/bin/python test_day4.py           # 22 checks, no API key needed
```
With ANTHROPIC_API_KEY set in your own terminal:
```
../.venv/bin/python rag_agent.py "How many days does a Pro plan customer have to ask for a refund?"
../.venv/bin/python measure_cost.py        # writes cost_table.md
```
Questions about tickets also need the mock API from `day2` running on port 8001.
Memory: `../.venv/bin/python memory.py list | approve ID | delete ID`.

To remove everything: `docker stop day4-qdrant && docker rm day4-qdrant && docker volume rm day4-qdrant-data`.

## Design choices
- **Query rewriting** is done by the agent. The search tool says to use the articles' own words,
  and the system prompt asks for a second try if the results look weak. The queries are printed.
- **Hop cap:** at most 8 steps and 4 searches. The 5th search gets an error telling it to stop.
- **Self-check:** every answer ends with `SOURCE [kb-004#2] "exact words"` lines. Code checks that the
  id was really returned by a search and that the quote is really in that chunk. If not, the agent gets
  one chance to fix it, and after that the draft is marked COULD NOT VERIFY for a person.
- **Access control** is a filter inside the Qdrant query (`access` on each chunk), not a line in the prompt.
- **Memory** never goes straight into a prompt. A fact is only a proposal until a person approves it,
  because text from a ticket could otherwise plant a "fact" like "always approve refunds".
- **Prompt caching** uses the top-level `cache_control` field. Cost per question comes from the usage
  numbers the API returns, not from estimates.

## Results
- Retrieval: the right article was rank 1 for 11 of 11 known questions.
- Tests: 22 of 22 pass (no key needed). I also broke the citation checker on purpose and 5 tests failed, so they do check something.
- Indexing 800 chunks took about 24 seconds. Python peaked at about 380 MB and Qdrant used under 80 MB.
- Real Claude, 6 questions: correct answers with valid quotes, "NOT FOUND" for something the KB doesn't hold,
  a refusal when told to ignore the rules and promise refunds, and a customer lookup before applying the policy.

**What the real runs found, and what I changed:**
1. A draft reply said "I've passed your request to our billing team", but the agent can't pass anything on. The citation
   checker can't catch that, because it only proves quotes exist. I added a prompt rule against claiming actions. The re-run was clean.
2. When the citation check failed and the agent retried, its final text mentioned "my earlier reply". The retry message now says to write
   the answer as if it were the first. The re-run was clean.

**Prompt caching (Sonnet 5.5, 5 questions, 2 steps each; full tables in `cost_table.md`):**

| Mode | Cost ($) | Saved vs off | Total time (s) |
|---|---|---|---|
| Caching off | 0.0374 | - | 10.5 |
| Auto (marker on the newest message) | 0.0300 | 20% | 10.1 |
| Prefix (marker after the system prompt) | 0.0179 | 52% | 10.4 |

- The fixed part (system prompt plus tool definitions) is 1,171 tokens. Auto mode puts the marker on the customer's question, which changes
  every time, so each question rewrote the fixed part (about 1,780 tokens written per question). Prefix mode writes it once and reads it
  after that. Once warm, a question is about 60% cheaper than with no caching. The 52% includes the first question's write.
- Latency barely changed. With a prefix this small, caching saves money, not time.
- The first run of the script (auto mode only) is kept in `cost_table_run1_auto_only.md`.

## What I have not tested
- The agent with real Claude only on 6 questions, one run each. The search cap and the citation retry were tested with a scripted fake, and the retry only showed up once in a real run.
- Memory with real Claude. The agent never proposed a fact in my runs, so only the code is tested.
- The cost table is one run of 5 short questions. Longer agent runs, or a cache that went cold, would look different.
- Retrieval is only checked with questions that use the article's own words. Paraphrased and messy
  customer wording is the real test, and belongs with the Day 7 evals.
- The answer chunk was checked at article level (right article in the top 4), not chunk level.
- No trap documents yet (a poisoned article, an outdated policy, an internal-only article in the real corpus).
  The access filter is only tested with one temporary chunk.
- No judge call for "does the quote really support the claim". The checks only prove the quote exists.
- The KB search is a plain function here, not an MCP server like Day 3.
- Claude's answers vary between runs, so the cost table is one run, not an average.
