"""Start the real gateway with a pre-filled in-memory cache, so cache-hit load can be measured with no API key.
  python serve_for_bench.py            # serves on http://127.0.0.1:8011, API key: benchkey
Writes bench_prompts.json: the prompts that really are served from the cache."""
import os, json
os.environ.update(API_KEYS_JSON='{"benchkey":"bench"}', GROQ_API_KEY="not-used-only-cache-hits", RATE_LIMIT="1000000/minute")
os.environ.pop("SEED_ON_START", None)
from common import C, GW
from intents import FAQ, DOCS
prompts = [q for line in (FAQ + "\n" + DOCS).split("\n") for q in line.split("|")]
for q in prompts:
    C.store_in_cache(q, "cached answer " * 40, session_id="bench")
n = 0
while C._collection.count() < 300:
    C.store_in_cache(f"What is catalogue item number {n} used for?", "filler", session_id="bench"); n += 1
hits = [q for q in prompts if C.check_cache(q, session_id="bench")[0]]
json.dump(hits, open("bench_prompts.json", "w"))
print(f"{C._collection.count()} entries cached, {len(hits)} prompts verified as hits", flush=True)
os.chdir(GW)
from app.main import app
import uvicorn
uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8011")), log_level="warning")
