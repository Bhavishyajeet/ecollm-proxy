"""Warm up the optiQ LLM cache with generic questions and rehearse the demo.

Phases
  1. seed      : send generic questions so they are stored in the cache
  2. variants  : send rephrasings; a cache hit means the paraphrase was recognised
  3. traps     : send look-alike questions that must NOT be answered from the cache

Usage (Git Bash, from the gateway/ folder, server already running):
  export WARMUP_API_KEY=<a key from API_KEYS_JSON>
  python warmup.py                 # all three phases
  python warmup.py --seed-only     # just fill the cache
  python warmup.py --delay 1.0     # slower, if Groq returns 429

Tip: use a different key than the one the demo UI sends. Statistics are kept
per client, so the demo dashboard then starts at zero while the cache is
already full (the cache itself is shared between clients).
"""
import argparse
import os
import sys
import time

import requests

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://127.0.0.1:8000")
API_KEY = os.getenv("WARMUP_API_KEY") or os.getenv("DEMO_API_KEY")

SEEDS = [
    # science and general knowledge
    "What is the capital of India?",
    "What is photosynthesis?",
    "Who painted the Mona Lisa?",
    "Who wrote the novel Pride and Prejudice?",
    "What is the largest ocean on Earth?",
    "What is the chemical symbol for gold?",
    "How many bones are in the adult human body?",
    "What is the speed of light in a vacuum?",
    "Why is the sky blue?",
    "What causes the seasons on Earth?",
    "What is the boiling point of water at sea level?",
    "What is the largest planet in the solar system?",
    "What is DNA?",
    "What is gravity?",
    "How do vaccines work?",
    # computer science
    "What is recursion?",
    "What is a linked list?",
    "What is the difference between a stack and a queue?",
    "What is Big O notation?",
    "What is a REST API?",
    "What is a mutex?",
    "What is a database index?",
    "What is the difference between TCP and UDP?",
    "What is object-oriented programming?",
    "What is machine learning?",
    "What is a hash table?",
    "How does binary search work?",
    "What is Git used for?",
    "What is cloud computing?",
    # maths
    "What is the Pythagorean theorem?",
    "What is a prime number?",
    "What is the area of a circle?",
    # used by the trap checks below
    "What is the capital of Punjab, India?",
    "Is a square a rectangle?",
]

# (rephrasing, the seed it paraphrases). A hit is nice to have, not guaranteed.
VARIANTS = [
    "What's the capital city of India?",
    "Can you explain photosynthesis?",
    "Which artist painted the Mona Lisa?",
    "Explain recursion in programming.",
    "Explain what a mutex is.",
    "Explain the Pythagorean theorem.",
    "Define a prime number.",
    "Explain what a REST API is.",
    "How fast does light travel in a vacuum?",
    "What makes the sky look blue?",
    "Which is the biggest ocean on Earth?",
    "Explain machine learning.",
    "Explain what a linked list is.",
]

# Look-alike questions. Answering these from the cache would be a WRONG hit.
TRAPS = [
    "What is the capital of Punjab, Pakistan?",
    "Is a rectangle a square?",
]


def ask(session, prompt, retries=3):
    for attempt in range(retries + 1):
        started = time.time()
        r = session.post(
            f"{GATEWAY_URL}/chat",
            json={"prompt": prompt},
            headers={"X-API-Key": API_KEY},
            timeout=60,
        )
        elapsed = time.time() - started
        if r.status_code == 200:
            return r.json(), elapsed
        if r.status_code == 429 and attempt < retries:
            print(f"   429 (rate limit), waiting 15 s then retrying ({attempt + 1}/{retries})")
            time.sleep(15)
            continue
        if r.status_code in (401, 422):
            sys.exit(f"HTTP {r.status_code}: check WARMUP_API_KEY and that the server is running")
        print(f"   HTTP {r.status_code}: {r.text[:120]}")
        return None, elapsed
    return None, 0.0


def run_phase(session, title, prompts, delay, expect=None):
    print(f"\n=== {title} ({len(prompts)} prompts) ===")
    counts = {"cache": 0, "groq": 0, "failed": 0}
    wrong = []
    for prompt in prompts:
        data, elapsed = ask(session, prompt)
        if data is None:
            counts["failed"] += 1
            continue
        source = data["source"]
        sim = data.get("similarity", data.get("best_similarity"))
        sim_text = f"{sim:.3f}" if isinstance(sim, (int, float)) else "  -  "
        kind = "cache" if source == "cache" else "groq"
        counts[kind] += 1
        flag = ""
        if expect == "miss" and kind == "cache":
            flag = "   <-- WRONG HIT"
            wrong.append(prompt)
        print(f"{source:13} sim={sim_text} {elapsed:5.2f}s | {prompt}{flag}")
        time.sleep(delay)
    print(f"summary: {counts['cache']} from cache, {counts['groq']} from Groq, {counts['failed']} failed")
    return wrong


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed-only", action="store_true")
    parser.add_argument("--delay", type=float, default=0.5, help="pause between requests (s)")
    args = parser.parse_args()

    if not API_KEY:
        sys.exit("Set WARMUP_API_KEY first, e.g.: export WARMUP_API_KEY=<key from API_KEYS_JSON>")

    session = requests.Session()
    run_phase(session, "1. seed", SEEDS, args.delay)
    if args.seed_only:
        return

    run_phase(session, "2. paraphrase variants (hits expected for some)", VARIANTS, args.delay)
    wrong = run_phase(session, "3. look-alike traps (must all be misses)", TRAPS, args.delay, expect="miss")
    if wrong:
        print("\nWARNING: wrong cache hits found. Do not demo these until fixed.")
    else:
        print("\nAll traps were correctly kept out of the cache.")


if __name__ == "__main__":
    main()