import chromadb
from chromadb.utils import embedding_functions

# Use the SAME model from Stage 2 instead of letting Chroma download its own
sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

client = chromadb.PersistentClient(path="./test_chroma_db")

collection = client.get_or_create_collection(
    name="test_prompts",
    embedding_function=sentence_transformer_ef,
    metadata={"hnsw:space": "cosine"},
)

collection.add(
    documents=[
        "What is the capital of France?",
        "How do I bake a chocolate cake?",
        "Write a Python function to sort a list",
    ],
    ids=["prompt_1", "prompt_2", "prompt_3"],
)

results = collection.query(
    query_texts=["What's the capital city of France?"],
    n_results=1,
)

print("Closest match found:", results["documents"][0][0])
print("Distance (lower = more similar):", results["distances"][0][0])