import chromadb
from app.embeddings import embed_text

_client = chromadb.PersistentClient(path="./data/chroma_db")

_collection = _client.get_or_create_collection(
    name="semantic_cache",
    metadata={"hnsw:space": "cosine"},
)

SIMILARITY_THRESHOLD = 0.90


def check_cache(prompt: str):
    """
    Returns (True, cached_answer, similarity) if a close-enough match exists.
    Returns (False, None, best_similarity_or_None) if it's a cache miss.
    """
    if _collection.count() == 0:
        return False, None, None

    vector = embed_text(prompt)
    results = _collection.query(query_embeddings=[vector], n_results=1)

    distance = results["distances"][0][0]
    similarity = 1 - distance

    if similarity >= SIMILARITY_THRESHOLD:
        cached_answer = results["metadatas"][0][0]["answer"]
        return True, cached_answer, similarity

    return False, None, similarity


def store_in_cache(prompt: str, answer: str):
    """Save a new prompt+answer pair so future similar prompts can hit the cache."""
    import uuid
    vector = embed_text(prompt)
    _collection.add(
        ids=[str(uuid.uuid4())],
        embeddings=[vector],
        metadatas=[{"prompt": prompt, "answer": answer}],
    )