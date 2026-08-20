import re
import time
import uuid
import chromadb
from app.embeddings import embed_text

_client = chromadb.PersistentClient(path="./data/chroma_db")

_collection = _client.get_or_create_collection(
    name="semantic_cache",
    metadata={"hnsw:space": "cosine"},
)

SIMILARITY_THRESHOLD = 0.90
CACHE_TTL_SECONDS = 21600  # 6 hours - placeholder, will be tuned to match the actual SIH PS once confirmed

TIME_SENSITIVE_KEYWORDS = [
    "today", "now", "current", "currently", "right now",
    "wait time", "queue", "status", "deadline", "due date",
    "live", "latest", "this week", "token number",
]

# Matches ID-like tokens: any sequence with 3+ digits, optionally mixed with
# letters (covers passport numbers, application IDs, PNR-style codes, etc).
# This is a deliberately simple, explainable heuristic - not full NER - same
# design philosophy as the routing heuristic elsewhere in this project.
_ENTITY_PATTERN = re.compile(r"\b[A-Za-z]*\d[\dA-Za-z]{2,}\b")


def _extract_entities(text: str) -> set:
    matches = _ENTITY_PATTERN.findall(text)
    return {m.upper() for m in matches if sum(c.isdigit() for c in m) >= 3}


def _is_time_sensitive(prompt: str) -> bool:
    lowered = prompt.lower()
    return any(keyword in lowered for keyword in TIME_SENSITIVE_KEYWORDS)


def check_cache(prompt: str):
    if _is_time_sensitive(prompt):
        return False, None, None

    if _collection.count() == 0:
        return False, None, None

    vector = embed_text(prompt)
    results = _collection.query(query_embeddings=[vector], n_results=1)

    distance = results["distances"][0][0]
    similarity = 1 - distance

    if similarity >= SIMILARITY_THRESHOLD:
        metadata = results["metadatas"][0][0]

        # Entity-leak guard: if either the new prompt or the cached prompt
        # contains an ID-like token, and they don't match exactly, this is
        # NOT the same question - force a miss even though similarity is high.
        incoming_entities = _extract_entities(prompt)
        cached_entities = _extract_entities(metadata["prompt"])

        if (incoming_entities or cached_entities) and incoming_entities != cached_entities:
            return False, None, similarity

        cached_at = metadata.get("created_at", 0)
        age_seconds = time.time() - cached_at
        if age_seconds > CACHE_TTL_SECONDS:
            return False, None, similarity

        return True, metadata["answer"], similarity

    return False, None, similarity


def store_in_cache(prompt: str, answer: str):
    vector = embed_text(prompt)
    _collection.add(
        ids=[str(uuid.uuid4())],
        embeddings=[vector],
        metadatas=[{
            "prompt": prompt,
            "answer": answer,
            "created_at": time.time(),
        }],
    )
