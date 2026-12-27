"""Search over the indexed knowledge base. Used by the agent as the search_kb tool.
The access filter is part of the database query, not the prompt."""
from pathlib import Path

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models

HERE = Path(__file__).resolve().parent
MODEL = "BAAI/bge-small-en-v1.5"      # 384 numbers per chunk, about 67 MB, runs on the CPU
COLLECTION = "kb"
QDRANT_URL = "http://127.0.0.1:6333"

_model = None


def embedder():
    global _model
    if _model is None:
        _model = TextEmbedding(MODEL, cache_dir=str(HERE / ".model_cache"))
    return _model


def client():
    return QdrantClient(url=QDRANT_URL)


def search_kb(query, k=4, allowed=("public",)):
    """Returns the k closest chunks that the caller is allowed to see."""
    vector = list(embedder().query_embed([query]))[0].tolist()
    only_allowed = models.Filter(must=[models.FieldCondition(
        key="access", match=models.MatchAny(any=list(allowed)))])
    hits = client().query_points(COLLECTION, query=vector, limit=k, query_filter=only_allowed,
                                 with_payload=True).points
    return [{"id": h.payload["chunk_id"], "title": h.payload["title"], "section": h.payload["section"],
             "score": round(h.score, 3), "text": h.payload["text"]} for h in hits]
