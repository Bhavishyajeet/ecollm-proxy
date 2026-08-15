# EcoLLM-Proxy

An intelligent token-compression and cost-optimization AI gateway, with three ways in: a rule-based desktop voice assistant ("Bhavishya"), a browser-based web interface with voice support, and a live analytics dashboard. Built from scratch, entirely on free tiers, as a hands-on learning project.

## What this is

EcoLLM-Proxy sits between a client and an LLM provider (Groq, free tier). Before any query reaches the LLM, it passes through two cost-saving layers:

1. **Semantic cache** — a local ChromaDB vector store checks whether a semantically similar question has been answered before. If so, the cached answer is returned instantly, with zero LLM cost.
2. **Tiered routing** — on a cache miss, a lightweight heuristic decides whether the query needs a stronger reasoning model (code, math, long/complex prompts) or a standard one, and routes accordingly.

The same gateway serves three different front doors:
- **Bhavishya** — a rule-based Python desktop assistant (voice + text) that forwards any command it doesn't recognize to EcoLLM-Proxy instead of failing.
- **A web UI** (`/ui`) — a zero-install browser page with voice input/output built on the browser's native Web Speech API (no Python, no PyAudio). Styled around an Indian railway reservation counter: every answer comes back as a stamped "ticket" showing which line it was routed on.
- **A live dashboard** (`dashboard.py`, Streamlit) — real-time gateway metrics plus historical benchmark visualization.

## Architecture

```
User (voice or text)
        │
        ├─► Bhavishya assistant (desktop, rule matcher)
        │         │
        │         ├─► Known command → handled instantly, no network call
        │         └─► No match → forwarded to /chat
        │
        └─► Web UI (/ui, browser voice via Web Speech API)
                  │
                  └─► forwarded to /chat
                              │
                              ├─► Rate limit check (10 requests/minute per IP)
                              │
                              ├─► Semantic cache check (ChromaDB + all-MiniLM-L6-v2, cosine similarity)
                              │     ├─► similarity ≥ 0.90 → return cached answer (near-zero latency, zero cost)
                              │     └─► below threshold → continue
                              │
                              └─► Routing heuristic (regex + length threshold)
                                    ├─► code/math/long → Groq openai/gpt-oss-120b ("heavy")
                                    └─► otherwise → Groq openai/gpt-oss-20b ("standard")
                                    (answer stored back into cache either way;
                                     every request updates live counters exposed at /stats)
```

## Repo structure

```
ecollm-proxy/
├── gateway/                  # FastAPI cost-optimization gateway
│   ├── app/
│   │   ├── main.py           # /chat, /stats, /ui — ties everything together, rate limiting
│   │   ├── embeddings.py     # sentence-transformers wrapper (all-MiniLM-L6-v2)
│   │   ├── cache.py          # ChromaDB semantic cache (cosine similarity)
│   │   ├── llm_client.py     # Groq API client, standard/heavy model selection
│   │   └── router.py         # heuristic: does this prompt need the heavy model?
│   ├── static/
│   │   └── index.html        # end-user web UI, browser voice input/output
│   ├── data/chroma_db/       # persisted vector store (gitignored)
│   ├── eval/
│   │   ├── eval_dataset.csv  # 47 hand-written prompts across 3 categories
│   │   ├── run_benchmark.py  # runs the eval set through /chat, records results
│   │   └── results_run*.csv  # benchmark output, one file per run
│   ├── dashboard.py          # Streamlit dashboard: live gateway stats + historical results
│   ├── .env.example
│   └── requirements.txt
│
├── assistant/                 # Bhavishya - rule-based voice/text assistant
│   ├── bhavishya.py            # wake-word + typed commands, falls back to EcoLLM-Proxy
│   └── requirements.txt        # separate deps (pyttsx3, SpeechRecognition, PyAudio, requests)
│
└── README.md
```

## Setup

**Requirements:**
- Python 3.12 or 3.13 for the `assistant/` folder specifically — as of mid-2026, `PyAudio` (needed for voice input) does not yet have prebuilt wheels for Python 3.14. The `gateway/` folder has no such constraint and can run on any modern Python 3.10+.
- A free Groq API key from [console.groq.com/keys](https://console.groq.com/keys)

**Gateway:**
```bash
cd gateway
python -m venv venv
source venv/Scripts/activate      # Windows Git Bash
pip install -r requirements.txt
cp .env.example .env              # paste your Groq key
uvicorn app.main:app --reload
```

**Web UI:** with the gateway running, visit `http://127.0.0.1:8000/ui`. Voice input/output uses the browser's Web Speech API — works in Chrome and Chromium-based browsers; the mic button disables itself gracefully on unsupported browsers (e.g. Firefox).

**Assistant** (in a second terminal):
```bash
cd assistant
py -3.13 -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
python bhavishya.py
```
Say the wake word or type a command. Anything Bhavishya doesn't recognize is forwarded to the gateway automatically.

**Dashboard** (in a third terminal, gateway must already be running):
```bash
cd gateway
source venv/Scripts/activate
streamlit run dashboard.py
```
Opens at `http://localhost:8501`. Top section shows live counters from `/stats`; bottom section visualizes the most recent benchmark run.

## Sharing this project with others

There is currently **no live, publicly hosted deployment** of this project — see "Deployment status" below for why. To use or review it, the working path is:

```bash
git clone https://github.com/Bhavishyajeet/ecollm-proxy.git
cd ecollm-proxy
```
Then follow the Setup steps above. Each collaborator needs their own free Groq API key in their own local `.env` — never share a real key directly.

## Deployment status: attempted, not currently live

A free-tier deployment to Render was attempted and is documented here rather than hidden, in keeping with this project's practice of recording real engineering findings rather than just successes.

**What happened:** the build itself succeeded after fixing a dependency conflict (see incident #7 below), but the running application exceeded Render's free-tier memory limit (512MB) and was killed at runtime — `torch`, `sentence-transformers`, and `chromadb` loading together genuinely need more headroom than the free tier provides.

**Why this wasn't pushed through immediately:** three real options exist to fix it — swap to a lighter, non-PyTorch embedding approach (e.g. ONNX-based) to cut memory footprint; deploy a trimmed-down service exposing only `/chat` and `/ui` without the heavier dashboard-adjacent dependencies; or upgrade to a paid tier. Each is a legitimate fix, none was rushed through under time pressure, since a documented, understood limitation is more defensible than a live demo that could crash mid-pitch.

**Current state:** the project runs correctly and fully-featured locally, and is shared via GitHub clone rather than a public URL. This is treated as an open item, not a hidden gap.

## Security note

`/chat` is rate-limited to 10 requests/minute per IP address (via `slowapi`), which prevents the worst-case abuse (a script spamming thousands of requests against the free Groq quota). This is a lightweight, honest safeguard, not full production security — it doesn't stop sustained abuse from a single IP staying just under the limit, or many different IPs each requesting independently. A real production deployment of this pattern (e.g. the CPGRAMS/citizen-grievance-chatbot use case this project is pitched around) would need proper per-client authentication and quota management, not per-IP throttling alone. The cache is also currently shared across all visitors rather than partitioned per user/session — worth a design note for any sensitive-query use case.

## Real issues hit and fixed during development

Documented here deliberately — these are genuine engineering findings, not just a changelog.

**1. Groq model deprecation mid-project.** `llama-3.1-8b-instant` and `llama-3.1-70b-versatile` were decommissioned by Groq with no prior warning while this project was being built (confirmed via a live `groq.BadRequestError: model_decommissioned`). Migrated to `openai/gpt-oss-20b` / `openai/gpt-oss-120b`. **Lesson:** hardcoded model names are a real maintenance liability in any LLM-gateway product — providers can retire models with only weeks of notice, and a production system needs either a config-driven model registry or a fallback chain, not a hardcoded string.

**2. PyAudio has no Python 3.14 wheels yet.** Spent significant setup time before realizing the assistant's voice stack needed to run on Python 3.12/3.13 specifically, installed alongside (not replacing) the system's default 3.14, using the Windows `py -3.13` launcher. Documented as an explicit requirement rather than hidden.

**3. Persistent cache contaminates "fresh" benchmark runs.** An early benchmark run appeared to show a near-100% cache hit rate on a second pass — not because the system was performing well, but because every prompt from the first run was already stored in the (persistent, disk-backed) cache. **Lesson:** benchmarking any system with persistent state requires an explicit reset between runs, or you're measuring cumulative cache growth, not per-run accuracy.

**4. Stats counter placed after an early return.** The first version of the `/stats` tracking incremented `total_requests` after the cache-hit branch's early `return`, meaning hits were never counted toward the total — silently breaking the hit-rate calculation. Caught by manually verifying `total_requests == cache_hits + cache_misses` after a live test, not by any automated check. **Lesson:** counters that live alongside early-return branches need the increment placed before any branching, and are worth a manual arithmetic sanity check rather than trusting the code "looks right."

**5. A CSV data-corruption incident, recovered via git history.** A batch-fix script (meant to correct an inconsistent column count in `eval_dataset.csv`, the result of extending the schema partway through the project) had a bug that silently dropped 22 of 47 rows instead of fixing them. Caught immediately by checking the row count after running it. Recovered fully using `git restore`, since the file had been committed in its correct state just before the script ran. **Lesson:** committing frequently, even mid-task, turns "did I just destroy my data" into a non-event — this is the practical argument for small, frequent commits, not just a best-practice platitude.

**6. Rate limit testing via manual browser clicks was unreliable.** An informal test (clicking the UI rapidly) suggested the rate limiter wasn't working, showing more successful requests than the configured limit. A controlled script sending 15 distinct prompts back-to-back showed the limiter working exactly as configured (10 succeeded, 5 correctly rejected with `429`). **Lesson:** manual, human-paced testing is a poor way to verify time-window-based logic — the timing is too inconsistent to trust; a scripted test removes that variable.

**7. A `pip freeze`-generated requirements.txt pinned an incompatible version, breaking a clean-environment build.** `requirements.txt` pinned `websockets==17.0.1` directly, which conflicted with `streamlit`'s own dependency constraint (`websockets<17`). This didn't surface locally, where pip's resolver had already settled on a working combination from incremental installs, but broke immediately on Render's fresh-environment build. Fixed by removing the manual pin and letting pip resolve a compatible version. **Lesson:** `pip freeze` captures what happened to work in one evolving local environment, not necessarily a minimal, conflict-free set of true requirements — worth testing installs in a genuinely clean environment before assuming `requirements.txt` is portable.

**8. Free-tier hosting memory limit hit at runtime, not build time.** The Render deployment's build succeeded, but the running service was killed for exceeding the free tier's 512MB memory cap once `torch`, `sentence-transformers`, and `chromadb` all loaded together. **Lesson:** a successful build is not the same as a successful deploy — memory-heavy ML dependencies need their runtime footprint checked against the actual hosting tier's limits, not just confirmed installable.

## Benchmark methodology and results

**Dataset:** `eval/eval_dataset.csv`, 47 hand-written prompts across three categories:
- **Factual Q&A pairs** (25 rows) — a baseline question followed by a differently-worded paraphrase, testing whether the cache recognizes semantic equivalence despite different vocabulary.
- **Code/math prompts** (8 rows) — algorithm and data-structure questions, testing the heavy-model routing heuristic.
- **Deceptively similar pairs** (12 rows) — same topic, near-identical sentence structure, but a *different correct answer* (e.g. "boiling point" vs. "freezing point" of water; capital vs. largest city of Australia). Designed specifically to probe false-positive cache risk.

**Method:** cache wiped clean before the run; each prompt sent through the live `/chat` endpoint; actual routing/cache outcome and similarity score recorded per row via `run_benchmark.py`.

### Key finding: threshold overlap between true paraphrases and deceptive pairs

| Category | Similarity range observed |
|---|---|
| Genuine paraphrases (should cache-hit) | 0.54 – 0.95 (most clustered 0.72–0.89) |
| Deceptively similar, factually different (should stay miss) | 0.78 – 0.84 |

Only 1 of 11 genuine paraphrase pairs cleared the 0.90 similarity threshold on a single pass. Lowering the threshold to ~0.80 to catch more true paraphrases would simultaneously cause several factually-different pairs (Mona Lisa painter vs. subject; WWI vs. WWII end dates; Earth-Sun vs. Earth-Moon distance) to false-positive as cache hits — returning a **confidently wrong answer**, which is worse than a cache miss.

**Conclusion:** a single cosine-similarity threshold cannot cleanly separate true paraphrases from deceptively-similar-but-factually-different questions in this embedding space. A production-safe semantic cache likely needs a secondary signal (e.g. key-entity/answer-target extraction to confirm the subject matches) rather than relying on similarity threshold tuning alone. This is a genuine, measured limitation of pure embedding-based caching — not a bug in this implementation.

### Routing accuracy

Of 8 code/math prompts, 5 correctly routed to the heavy model; 3 (linked-list/stack manipulation prompts without explicit math/algorithm keywords) fell through to the standard model, since they didn't match the regex patterns or exceed the word-count threshold. **Lesson:** keyword/length heuristics catch prompts that name algorithms explicitly (e.g. "Dijkstra's algorithm") but miss conceptually complex prompts phrased in plain language (e.g. "reverse a linked list and explain how pointers change") — a gap worth addressing with a broader pattern set or a lightweight classifier in a future iteration.

### A note on cross-category cache hits during benchmarking

Two rows in later categories (e.g. "Who painted the Mona Lisa?" and "When did World War II end?") registered as cache hits against near-duplicate questions asked earlier in the *same* benchmark run, despite belonging to a different intended test category. This wasn't a bug — the cache has no concept of your dataset's category boundaries, it just sees a growing pool of everything asked so far. **Lesson:** eval datasets need full-corpus awareness (checking for near-duplicate coverage of the same fact across categories), not just adjacent-pair awareness, when the system under test has persistent state within a single run.

## Roadmap

- [x] Async FastAPI gateway with semantic cache and tiered routing
- [x] Real Groq integration, verified live
- [x] Rule-based assistant integration (voice + text fallback)
- [x] Hand-written eval dataset with a genuine methodological finding
- [x] Live `/stats` endpoint and Streamlit dashboard
- [x] End-user web UI with browser-based voice input/output
- [x] Rate limiting on `/chat`
- [ ] Free-tier live deployment — attempted, blocked on a real memory-limit finding (see Deployment status above)
- [ ] LLMLingua prompt compression (Phase 2)
- [ ] Secondary cache-validation signal to address the threshold-overlap finding above
- [ ] Per-client authentication for production-grade abuse protection (beyond per-IP rate limiting)

## Notes on cost claims

This project runs entirely on free tiers (Groq free tier, local ChromaDB, local embeddings). Any "$ saved" figures are a **simulated** comparison against public GPT-4o pricing for illustrative purposes — clearly distinct from a real production cost saving, and described as such throughout.