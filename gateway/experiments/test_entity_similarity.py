from app.embeddings import embed_text

THRESHOLD = 0.90


def cos(a, b):
    # vectors are normalized (verified by a test), so the dot product is the cosine
    return sum(x * y for x, y in zip(a, b))


PAIRS = [
    ("What is the financial outlook for Tata?", "What is the financial outlook for Reliance?"),
    ("who is the CEO of Google", "who is the CEO of Microsoft"),
    ("what is the capital of France", "what is the capital of Germany"),
    ("what is the capital of Punjab, India", "what is the capital of Punjab, Pakistan"),
    ("what is a mutex", "what is a semaphore"),
]

for a, b in PAIRS:
    sim = cos(embed_text(a), embed_text(b))
    verdict = "AT/ABOVE threshold" if sim >= THRESHOLD else "below threshold"
    print(f"{sim:.3f} {verdict} | {a}  ||  {b}")