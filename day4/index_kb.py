"""Splits the articles into chunks, embeds them and stores them in Qdrant (running on localhost).
Run:  ../.venv/bin/python index_kb.py        (start the day4-qdrant container first)
"""
import re
from pathlib import Path

from qdrant_client import models

from kb_search import COLLECTION, HERE, client, embedder

BATCH = 16          # small batches keep memory low


def chunks_of(path):
    """One chunk per '## section', each starting with the article title so it makes sense alone."""
    text = path.read_text()
    title = re.search(r"^# (.+)$", text, re.M).group(1)
    category = re.search(r"^category: (.+)$", text, re.M).group(1)
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    for i, part in enumerate(parts, 1):
        section, _, body = part.partition("\n")
        yield {"chunk_id": f"{path.stem}#{i}", "doc_id": path.stem, "title": title, "category": category,
               "section": section.strip(), "access": "public",
               "text": f"{title} - {section.strip()}\n{body.strip()}"}


def main():
    chunks = [c for p in sorted((HERE / "corpus").glob("kb-*.md")) for c in chunks_of(p)]
    db = client()
    if db.collection_exists(COLLECTION):
        db.delete_collection(COLLECTION)
    db.create_collection(COLLECTION, vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE))
    model = embedder()
    for start in range(0, len(chunks), BATCH):
        batch = chunks[start:start + BATCH]
        vectors = list(model.embed([c["text"] for c in batch]))
        db.upsert(COLLECTION, points=[models.PointStruct(id=start + i, vector=v.tolist(), payload=c)
                                      for i, (c, v) in enumerate(zip(batch, vectors))])
    print(f"indexed {len(chunks)} chunks from {len(set(c['doc_id'] for c in chunks))} articles")


if __name__ == "__main__":
    main()
