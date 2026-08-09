from sentence_transformers import SentenceTransformer
from sentence_transformers.util import cos_sim

model = SentenceTransformer("all-MiniLM-L6-v2")

sentence_a = "What is the capital of France?"
sentence_b = "What's the capital city of France?"
sentence_c = "How do I bake a chocolate cake?"

embedding_a = model.encode(sentence_a)
embedding_b = model.encode(sentence_b)
embedding_c = model.encode(sentence_c)

print("Similarity A vs B (should be HIGH):", cos_sim(embedding_a, embedding_b).item())
print("Similarity A vs C (should be LOW):", cos_sim(embedding_a, embedding_c).item())