# EcoLLM-Proxy

An intelligent token-compression and cost-optimization AI gateway, with three ways in: a rule-based desktop voice assistant ("Bhavishya"), a browser-based web interface with voice support, and a live analytics dashboard. Built from scratch, entirely on free tiers, as a hands-on learning project.

## What this is

EcoLLM-Proxy sits between a client and an LLM provider (Groq, free tier). Before any query reaches the LLM, it passes through two cost-saving layers:

1. **Semantic cache** — a local ChromaDB vector store checks whether a semantically similar question has been answered before. If so, the cached answer is returned instantly, with zero LLM cost. The cache includes four safeguards beyond raw similarity matching (see "Cache safety mechanisms" below): TTL-based expiry, a time-sensitive keyword bypass, a numeric entity-leak guard, and a curated category-mismatch guard.
2. **Tiered routing** — on a cache miss, a lightweight heuristic decides whether the query needs a stronger reasoning model (code, math, long/complex prompts) or a standard one, and routes accordingly.

The same gateway serves three different front doors:
- **Bhavishya** — a rule-based Python desktop assistant (voice + text) that forwards any command it doesn't recognize to EcoLLM-Proxy instead of failing.
- **A web UI** (`/ui`) — a zero-install browser page with voice input/output built on the browser's native Web Speech API (no Python, no PyAudio). Styled around an Indian railway reservation counter: every answer comes back as a stamped "ticket," and a live "departure board" shows running totals including simulated cost savings.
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
                              ├─► Input validation (reject empty/whitespace-only/oversized prompts)
                              │
                              ├─► Rate limit check (10 requests/minute per IP)
                              │
                              ├─► Time-sensitive keyword check → bypass cache entirely if matched
                              │
                              ├─► Semantic cache check (ChromaDB + all-MiniLM-L6-v2, cosine similarity)
                              │     ├─► similarity ≥ 0.90 →
                              │     │     ├─► Numeric entity mismatch (e.g. different ID number) → force miss
                              │     │     ├─► Category-term mismatch (e.g. "India" vs "Pakistan") → force miss
                              │     │     ├─► Older than TTL (6hr default) → force miss
                              │     │     └─► otherwise → return cached answer (near-zero latency, zero cost)
                              │     └─► below threshold → continue
                              │
                              └─► Routing heuristic (regex + length threshold)
                                    ├─► code/math/long → Groq openai/gpt-oss-120b ("heavy")
                                    └─► otherwise → Groq openai/gpt-oss-20b ("standard")
                                    (Groq failures — rate limits, timeouts, connection errors,
                                     auth errors — are caught and mapped to appropriate HTTP
                                     status codes rather than crashing the request.
                                     Answer stored back into cache either way, with a timestamp;
                                     every request updates live counters — including tokens and
                                     simulated ₹ saved — exposed at /stats)
```

## Cache safety mechanisms

Added iteratively, first after an external review (a friend's teacher + an AI critique tool), then after a live bug found through the project's own manual testing:

- **Time-sensitive keyword bypass**: prompts containing terms like "today," "current," "wait time," "status," or "deadline" skip the cache entirely, since their correct answer can change without the wording itself changing.
- **TTL (time-to-live) expiry**: every cached answer is timestamped; entries older than a configurable window (6 hours by default — a placeholder pending tuning against real-world usage patterns) are treated as stale and re-answered fresh.
- **Numeric entity-leak guard**: before trusting a cache hit, both the new prompt and the originally cached prompt are scanned for ID-like tokens (a regex heuristic — 3+ digits, optionally mixed with letters). If either contains an identifier and they don't match exactly, the cache hit is rejected. This prevents Citizen A's answer about their specific application/passport ID from being served to Citizen B, who asked a structurally identical question with a different ID.
- **Category-mismatch guard**: a curated word-list check for commonly-confused proper nouns that carry no digits (so the numeric guard above can't catch them) — currently covering ~20 major countries and all Indian states/UTs. If the new and cached prompts reference *different* members of the same category (e.g. "capital of Punjab, **India**" vs "capital of Punjab, **Pakistan**"), the cache hit is rejected even at very high similarity (0.95 in the case that surfaced this bug).

**Honest limitation, stated plainly rather than glossed over**: the category-mismatch guard is a curated list, not real Named Entity Recognition — it only catches confusions among terms explicitly included. Real gaps that remain open, found through direct testing, not left as a hidden assumption:
- Countries/places outside the current list (e.g. two similarly-named smaller nations)
- **Negation flips** — "is X legal" vs "is X illegal" — nearly identical wording, opposite meaning, no proper noun involved at all, not caught by any current mechanism
- **Antonym/comparative pairs** — "largest state" vs "smallest state," "cheapest" vs "most expensive" — same structure, opposite qualifier
- Confusable entities outside geography — company names, person names, product names
- A production-grade fix for this class of problem needs either a real NER model or a verification step (e.g. asking the LLM itself whether two questions share the same answer before trusting a cache hit) — both larger undertakings than reasonable to fully close within this project's current scope. Documented here explicitly rather than silently patched category-by-category.

## Automated test suite

39 automated tests (`pytest`), covering every module in `gateway/app/`, all mocked — no live Groq calls, no real ChromaDB writes during test runs:

| Area | Tests | Approach |
|---|---|---|
| Cache safety guards (`cache.py`) | 10 | Pure function tests — real bug scenarios (e.g. the Punjab India/Pakistan case) plus edge cases (case-insensitivity, short digit tokens) |
| `check_cache` / `store_in_cache` (`cache.py`) | 5 | ChromaDB and the embedding model fully mocked via `pytest-mock` |
| `/chat`, `/stats` endpoints (`main.py`) | 10 | FastAPI `TestClient`, with `check_cache`/`ask_groq`/`store_in_cache` mocked at the `app.main` import site |
| Routing heuristic (`router.py`) | 4 | Pure function tests, no mocking needed |
| Groq client (`llm_client.py`) | 2 | Groq SDK client mocked via `MagicMock` |
| Embeddings (`embeddings.py`) | 2 | Run against the real model — verifies output shape and that vectors are properly normalized |

Run with:
```bash
cd gateway
pytest -v
```

**Real findings from building this suite:**
- Importing `cache.py` triggers real ChromaDB client creation and embedding model load at module level — even fully-mocked tests pay this cost once per test session (~20-90s before the ONNX switch below; a cleaner long-term fix would be lazy-loading these via dependency injection).
- Pytest's default test discovery picked up root-level manual scripts (`groq_test.py`, etc.) that fire real, unmocked API calls at import time — these aren't test files, they're debug scripts left in the repo root. Fixed with a `pytest.ini` scoping discovery to `tests/` only.
- Writing a test for the numeric-entity-leak guard surfaced a real edge case: "Mumbai, India" vs "Delhi, India" initially looked like it should *not* be a category mismatch (same country), but Delhi is itself a Union Territory in the guard's state list — so the guard correctly flags it as a mismatch. The guard was right; the first draft of the test was wrong.

## Groq API failure handling

`/chat` previously had no error handling around the Groq call — any Groq-side failure (timeout, rate limit, invalid key, connection drop) surfaced as an unhandled exception. Now caught and mapped explicitly:

| Groq exception | HTTP status returned | Reasoning |
|---|---|---|
| `RateLimitError` | 429 | Signals the client should retry |
| `APITimeoutError` | 504 | Gateway Timeout — upstream was slow |
| `APIConnectionError` | 503 | Service Unavailable — upstream unreachable |
| `AuthenticationError` | 500 | Server misconfiguration, not the client's fault |
| `InternalServerError` | 502 | Bad Gateway — problem on Groq's side |
| `GroqError` (catch-all) | 500 | Any other unexpected Groq-side issue |

All six paths are covered by tests using `pytest-mock`'s `side_effect` to simulate each exception type without a live API call.

## Input validation

`/chat` now rejects, with a `422` response, before any cache lookup or Groq call:
- Empty prompts (`min_length=1` via Pydantic `Field`)
- Whitespace-only prompts (a custom `field_validator`, since `min_length` alone doesn't catch `"   "`)
- Prompts over 2000 characters (`max_length=2000`)

All three paths are covered by dedicated tests.

## Deployment memory fix: PyTorch → ONNX runtime

**The problem:** the original embedding pipeline used `sentence-transformers`, which pulls in the full PyTorch runtime. Combined with `chromadb`, this pushed memory usage past Render's 512MB free-tier limit — the build succeeded, but the running service was killed at runtime.

**The fix:** switched `embeddings.py` from `sentence-transformers` to [`fastembed`](https://github.com/qdrant/fastembed) (Qdrant's ONNX-runtime-based embedding library), using the *same* underlying model (`sentence-transformers/all-MiniLM-L6-v2`, served via a pre-converted ONNX build) — so existing cached embeddings remain compatible; only the runtime changed, not the model weights. `torch`, `sentence-transformers`, and the now-orphaned `transformers` dependency were removed entirely from `requirements.txt`.

**Measured results:**
- App import memory cost: **218.1 MB** (measured via `psutil`, well within the 512MB free-tier limit)
- Test suite runtime: **~30-90s → 2.4-4.2s** (an unplanned but welcome side effect — no PyTorch import cost paid per test session anymore)
- All 39 tests pass unchanged after the swap — same function signature (`embed_text(text: str) -> list[float]`), same normalization behavior, verified explicitly by test

## Repo structure

```
ecollm-proxy/
├── gateway/                  # FastAPI cost-optimization gateway
│   ├── app/
│   │   ├── main.py           # /chat, /stats, /ui — routing, rate limiting, validation, error handling, financial analytics
│   │   ├── embeddings.py     # fastembed (ONNX) wrapper around all-MiniLM-L6-v2
│   │   ├── cache.py          # ChromaDB semantic cache + TTL, keyword bypass, entity guards
│   │   ├── llm_client.py     # Groq API client, standard/heavy model selection
│   │   └── router.py         # heuristic: does this prompt need the heavy model?
│   ├── tests/                 # pytest suite — 39 tests across all modules above
│   ├── static/
│   │   └── index.html        # end-user web UI, browser voice input/output, live cost dashboard
│   ├── data/chroma_db/       # persisted vector store (gitignored)
│   ├── eval/
│   │   ├── eval_dataset.csv  # 47 hand-written prompts across 3 categories
│   │   ├── run_benchmark.py  # runs the eval set through /chat, records results
│   │   └── results_run*.csv  # benchmark output, one file per run
│   ├── dashboard.py          # Streamlit dashboard: live gateway stats + historical results
│   ├── .env.example
│   ├── pytest.ini            # scopes test discovery to tests/, avoiding manual debug scripts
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

**Running the tests:**
```bash
cd gateway
pytest -v
```

**Web UI:** with the gateway running, visit `http://127.0.0.1:8000/ui`. Voice input/output uses the browser's Web Speech API — works in Chrome and Chromium-based browsers. The departure board shows live query counts, cache hit rate, routing breakdown, and simulated cost savings (tokens and ₹).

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
Opens at `http://localhost:8501`.

## Sharing this project with others

There is currently **no live, publicly hosted deployment** — see "Deployment status" below. To use or review it:

```bash
git clone https://github.com/Bhavishyajeet/ecollm-proxy.git
cd ecollm-proxy
```
Then follow the Setup steps above. Each collaborator needs their own free Groq API key in their own local `.env` — never share a real key directly.

## Deployment status

A free-tier deployment to Render was attempted; the build succeeded after fixing a dependency conflict (see incident #7 below), but the running application originally exceeded Render's free-tier memory limit (512MB) once `torch`, `sentence-transformers`, and `chromadb` all loaded together. This has since been fixed by switching to an ONNX-based embedding runtime (see "Deployment memory fix" above), which measured at 218.1 MB of app import cost — comfortably within the free-tier limit. An actual live deployment attempt against this fix is the next step.

## Security note

`/chat` is rate-limited to 10 requests/minute per IP address (via `slowapi`) — a lightweight, honest safeguard against script-based abuse of the free Groq quota, not full production security. It doesn't stop sustained abuse from a single IP staying under the limit, or many IPs acting independently. A real production deployment (e.g. the citizen-service chatbot use case this project targets) would need proper per-client authentication, not per-IP throttling alone. The cache is shared across all visitors rather than partitioned per user/session; the entity-leak and category-mismatch guards mitigate the worst cases of this, but a genuinely sensitive-data deployment would still want per-session cache partitioning as a further safeguard.

## Known presentation gap (unresolved)

An external review correctly noted that this project, in its current form, still leans toward reading as a developer tool in places (API docs, terminal-first workflows) rather than a purely citizen-facing service. The web UI and its cost-savings dashboard are a partial answer to this; a fuller presentation would frame any remaining terminal/admin tooling explicitly as backend infrastructure for government operators, not something an end citizen ever sees.

## Real issues hit and fixed during development

Documented here deliberately — these are genuine engineering findings, not just a changelog.

**1. Groq model deprecation mid-project.** `llama-3.1-8b-instant` and `llama-3.1-70b-versatile` were decommissioned by Groq with no prior warning (confirmed via a live `groq.BadRequestError: model_decommissioned`). Migrated to `openai/gpt-oss-20b` / `openai/gpt-oss-120b`. **Lesson:** hardcoded model names are a real maintenance liability — providers can retire models with only weeks of notice.

**2. PyAudio has no Python 3.14 wheels yet.** The assistant's voice stack needed Python 3.12/3.13 specifically, installed alongside (not replacing) the system's default 3.14, via the Windows `py -3.13` launcher.

**3. Persistent cache contaminates "fresh" benchmark runs.** An early benchmark run appeared to show a near-100% hit rate on a second pass — because every prompt from the first run was already cached. **Lesson:** benchmarking stateful systems requires an explicit reset between runs.

**4. Stats counter placed after an early return.** `total_requests` was incremented after the cache-hit branch's early `return`, silently undercounting. Caught by manually verifying `total_requests == cache_hits + cache_misses`. **Lesson:** counters near early-return branches need a manual arithmetic sanity check.

**5. A CSV data-corruption incident, recovered via git history.** A batch-fix script silently dropped 22 of 47 rows instead of fixing a column-count inconsistency. Recovered fully using `git restore`. **Lesson:** frequent commits turn "did I just destroy my data" into a non-event.

**6. Rate limit testing via manual browser clicks was unreliable.** Informal rapid-clicking suggested the limiter wasn't working; a controlled script sending 15 distinct prompts showed it working exactly as configured (10 succeeded, 5 correctly rejected). **Lesson:** manual, human-paced testing is a poor way to verify time-window-based logic.

**7. A `pip freeze`-generated requirements.txt pinned an incompatible version.** `websockets==17.0.1` conflicted with `streamlit`'s own constraint (`websockets<17`), breaking Render's clean-environment build though it worked locally. Fixed by removing the manual pin. **Lesson:** `pip freeze` captures what worked in one evolving local environment, not a minimal conflict-free requirement set.

**8. Free-tier hosting memory limit hit at runtime, not build time.** The Render build succeeded, but the running service was killed for exceeding the 512MB free-tier memory cap. Root-caused to `torch` + `sentence-transformers` + `chromadb` all loading together; fixed later by switching to an ONNX-based embedding runtime (see "Deployment memory fix" above). **Lesson:** a successful build is not the same as a successful deploy — and memory profiling should happen before choosing a hosting tier, not after being killed by it.

**9. Cache safety gaps identified by external review, not internal testing.** A structured critique (a friend's professor + an AI review tool) identified real weaknesses the project's own benchmark hadn't surfaced: no protection against serving one user's identifier-specific answer to another, no expiry for time-sensitive answers, and no cost figures visible in the live UI. All three fixed and verified. **Lesson:** a project's own test suite reflects what its author thought to test for; an external, adversarially-minded review consistently finds a different, often more security-relevant class of issue.

**10. A "the fix broke everything" report that was actually the fix working correctly.** After adding the numeric entity-leak guard, a test showed every question failing to hit the cache. Isolated the cause through progressively narrower tests before finding the core logic was correct — the specific test case (two prompts with *different* ID numbers) was supposed to miss, by design. **Lesson:** when a fix appears to break something, isolate each layer before assuming the new code is wrong.

**11. A live, real false-positive cache hit found through manual use, not the benchmark suite.** During ordinary testing (unrelated to the eval dataset), "what is capital of punjab india" and "what is the capital of punjab pakistan" scored 0.95 similarity and the cache incorrectly returned "Chandigarh" for both — despite the numeric entity-leak guard, since neither prompt contained digits. This is a direct, live instance of the exact threshold-overlap risk the project's own benchmark had already predicted in the abstract, now demonstrated concretely with a genuinely wrong, embarrassing answer. Fixed with a curated category-mismatch guard covering countries and Indian states/UTs (see "Cache safety mechanisms" above), with the guard's real remaining gaps (negation, antonyms, out-of-list entities) documented rather than assumed closed. **Lesson:** a benchmark dataset, however well designed, only tests what its author thought to include — ordinary, unscripted use of a finished system continues to surface real failure modes a fixed test suite won't catch, and finding one late is far better than a user finding it first.

**12. Pytest's default discovery picked up manual debug scripts with live API calls.** Running `pytest` from the project root collected `groq_test.py` — a manual script, not a test file — which fired a real (and in this case failing) Groq API call during test *collection*, before any actual test ran. Fixed by adding a `pytest.ini` that scopes discovery to `tests/` only. **Lesson:** filename conventions (`*_test.py`) that look like a safe pattern can accidentally sweep up unrelated scripts once a real test suite exists alongside them.

## Benchmark methodology and results

**Dataset:** `eval/eval_dataset.csv`, 47 hand-written prompts across three categories: factual Q&A paraphrase pairs (25), code/math prompts (8), and deceptively-similar-but-factually-different pairs (12) designed to probe false-positive cache risk.

**Method:** cache wiped clean before the run; each prompt sent through the live `/chat` endpoint; actual routing/cache outcome and similarity score recorded per row via `run_benchmark.py`.

### Key finding: threshold overlap between true paraphrases and deceptive pairs

| Category | Similarity range observed |
|---|---|
| Genuine paraphrases (should cache-hit) | 0.54 – 0.95 (most clustered 0.72–0.89) |
| Deceptively similar, factually different (should stay miss) | 0.78 – 0.84 |

Only 1 of 11 genuine paraphrase pairs cleared the 0.90 threshold. Lowering the threshold to catch more paraphrases would simultaneously cause factually-different pairs to false-positive as cache hits — a confidently wrong answer, worse than a miss. **This is not a theoretical concern**: incident #11 above is a live instance of exactly this failure mode, caught during ordinary use rather than the benchmark itself.

**Conclusion:** a single cosine-similarity threshold cannot cleanly separate true paraphrases from deceptively-similar-but-factually-different questions. The category-mismatch and numeric entity guards are a partial, curated-list answer to this; a general-purpose fix remains open (see "Cache safety mechanisms" limitations above).

### Routing accuracy

Of 8 code/math prompts, 5 correctly routed to the heavy model; 3 (linked-list/stack prompts without explicit math/algorithm keywords) fell through to the standard model. **Lesson:** keyword/length heuristics catch prompts naming algorithms explicitly but miss conceptually complex prompts phrased in plain language.

### A note on cross-category cache hits during benchmarking

Two rows in later categories registered as cache hits against near-duplicates asked earlier in the *same* run, despite belonging to a different intended test category. Not a bug — the cache has no concept of dataset category boundaries. **Lesson:** eval datasets need full-corpus awareness, not just adjacent-pair awareness.

## Roadmap

- [x] Async FastAPI gateway with semantic cache and tiered routing
- [x] Real Groq integration, verified live
- [x] Rule-based assistant integration (voice + text fallback)
- [x] Hand-written eval dataset with a genuine methodological finding
- [x] Live `/stats` endpoint and Streamlit dashboard
- [x] End-user web UI with browser-based voice input/output
- [x] Rate limiting on `/chat`
- [x] Financial analytics (tokens saved, simulated ₹ saved) surfaced live in the UI
- [x] TTL-based cache expiry and time-sensitive keyword bypass
- [x] Numeric entity-leak guard (mismatched ID numbers)
- [x] Category-mismatch guard (mismatched countries/states, e.g. India vs Pakistan)
- [x] Automated pytest suite (39 tests, all mocked, covers every module)
- [x] Groq API failure handling (rate limit, timeout, connection, auth, server errors → mapped HTTP statuses)
- [x] Input validation (empty, whitespace-only, oversized prompts)
- [x] Free-tier memory fix (PyTorch → ONNX embedding runtime, 218.1 MB measured)
- [ ] Live deployment against the fixed memory footprint — next step
- [ ] LLMLingua prompt compression (Phase 2)
- [ ] Per-category TTL tuning (currently one global 6-hour value)
- [ ] Multilingual support — scoped, not yet built into the web UI
- [ ] General negation/antonym false-positive protection (currently only geography is guarded)
- [ ] Per-session cache isolation (currently one global cache shared by all users)
- [ ] Structured logging/observability (only `/stats` exists; no log files for post-hoc debugging)
- [ ] Per-client authentication for production-grade abuse protection
- [ ] Consistent type hints across files
- [ ] CI/CD (GitHub Actions running tests on push)
- [ ] API versioning (`/v1/chat`)

## Notes on cost claims

This project runs entirely on free tiers (Groq free tier, local ChromaDB, local embeddings). Any "$ saved" / "₹ saved" figures are a **simulated** comparison against public GPT-4o pricing for illustrative purposes. Savings are calculated only on cache hits, not misses, to avoid overclaiming against a hypothetical baseline.