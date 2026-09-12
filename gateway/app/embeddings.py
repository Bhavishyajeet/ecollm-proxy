from fastembed import TextEmbedding

# Loaded ONCE when this module is first imported - not on every request.
# Switched from sentence-transformers (PyTorch-based) to fastembed (ONNX-based)
# to reduce memory footprint for free-tier deployment - see README for details.
# Same underlying model (all-MiniLM-L6-v2), different runtime, so existing
# cached embeddings remain compatible.
_model = TextEmbedding(model_name="sentence-transformers/all-MiniLM-L6-v2")


def embed_text(text: str) -> list[float]:
    """Turn a sentence into a vector (list of numbers) for similarity search."""
    embeddings = list(_model.embed([text]))
    return embeddings[0].tolist()