# gen-ai-loop

My work for the Ksolves Agentic AI training. One folder per day.

| Folder | What's in it |
|---|---|
| `day1/` | A raw agent loop on the Claude API with two tools (`agent.py`), and the pattern-selection note (`pattern_note.md`) |
| `day2/` | An agent with 5 ticketing tools, a fake ticketing + CRM API, an error-handling layer, failure tests, and the tool-design checklist |

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running

The API key is read from the environment. It is never stored in this repo.

```bash
read -s -p "Paste key (hidden): " ANTHROPIC_API_KEY; echo
export ANTHROPIC_API_KEY
```

**Day 1** (`--fake` runs without a key, using a scripted stand-in for Claude):
```bash
cd day1
python agent.py --fake
python agent.py "Is order 1002 refundable?"
```

**Day 2** (run from inside `day2/`, because the files import each other):
```bash
cd day2
python test_tools.py        # tools and error layer, no key needed
python test_failures.py     # the real agent under 9 failure scenarios, needs the key
```
