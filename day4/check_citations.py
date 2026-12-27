"""Free checks on an answer's citations. No model involved.
The agent must cite like:   SOURCE [kb-004#2] "exact words copied from that chunk"
"""
import re

SOURCE_LINE = re.compile(r'SOURCE \[(kb-\d{3}#\d+)\]\s*"(.+?)"')
ANY_CITE = re.compile(r"\[(kb-\d{3}#\d+)\]")


def _norm(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def check(answer, retrieved):
    """retrieved: {chunk_id: chunk_text} for everything the search tool returned in this run.
    Returns a list of problems. An empty list means the citations check out."""
    problems = []
    sources = SOURCE_LINE.findall(answer)
    if not sources:
        problems.append('no SOURCE lines. Cite like: SOURCE [kb-004#2] "exact words from the chunk"')
    for chunk_id, quote in sources:
        if chunk_id not in retrieved:
            problems.append(f"{chunk_id} was never returned by a search, so it cannot be cited")
        elif _norm(quote) not in _norm(retrieved[chunk_id]):
            problems.append(f'the quote for {chunk_id} does not appear in that chunk: "{quote[:60]}"')
    for chunk_id in set(ANY_CITE.findall(answer)):
        if chunk_id not in retrieved:
            problems.append(f"{chunk_id} is cited but was never returned by a search")
    return list(dict.fromkeys(problems))      # remove duplicates, keep order
