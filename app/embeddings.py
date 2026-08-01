from sentence_transformers import SentenceTransformer

# Loaded ONCE when this module is first imported - not on every request.
# This is the same reasoning from Stage 2, just now organized as a reusable module.
_model = SentenceTransformer("all-MiniLM-L6-v2")


def embed_text(text: str) -> list[float]:
    """Turn a sentence into a vector (list of numbers) for similarity search."""
    return _model.encode(text, normalize_embeddings=True).tolist()