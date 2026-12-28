# optiQ LLM

> **Formerly EcoLLM-Proxy.** The project was renamed optiQ LLM. The repository name and a few paths still say `ecollm-proxy`.

## Development and credits

optiQ LLM has been under development since April 2026. It was **not** made at a hackathon. A one-command demo script and a demo rehearsal were later prepared with the SYNAPSE hackathon (28 to 29 November 2026, Track 02: AI & Intelligent Automation) in mind.

**Credits.** The backend (the gateway, cache, guards and tests) was built by Bhavishyajeet Singla. The web user interface served at `/ui` was prepared by Nikhil Gahlawat, Mohit Singh and Khushi Gautam. The project was carried out under the mentorship of **Dr. Vijay Verma**.

**AI assistance.** AI tools were used in this project. The December 2026 offline evaluation was run with AI assistance: its scripts, the 220 trap and paraphrase pairs, the workload questions and the router prompts are AI-written. The code fixes it led to (the `december-fixes` patch with its 10 added tests) and the later repository cleanup were also written with AI assistance, as were the structure and wording of the project draft and the December edits to this README. The measurements and test results come from running the code. The earlier external review in issue #9 used a friend's teacher and an AI critique tool.

**What it is, in one line.** It uses only hosted models and needs no model training. It adds one layer under any assistant through a single `/chat` endpoint. Repeated questions are answered locally (median 42.5 ms in our latency runs, against a median of 1.30 s on the standard model route and 5.08 s on the heavy route, about 50 runs each), and local guards keep look-alike questions apart.

**Run the demo** (Git Bash, from `gateway/`): `bash demo.sh`. It starts the gateway with a demo rate limit, fills the cache with generic questions and opens the web interface.

**What we measured:** 81 automated tests; 11 of 13 rehearsal paraphrases answered from the cache; both look-alike traps ("Punjab, India" versus "Punjab, Pakistan", and "a square is a rectangle" versus "a rectangle is a square") kept out of the cache; 218.1 MB of memory at import. The rehearsal paraphrases were written by the developers, not by independent users, rupee savings are simulated, and the 0.90 threshold was not chosen from a held-out benchmark. A larger December 2026 offline evaluation (404,288 Quora question pairs plus 220 AI-written pairs) is summarised in "December 2026 evaluation" below. See the limitations below.

An intelligent token-compression and cost-optimization AI gateway, with three ways in: a rule-based desktop voice assistant ("Bhavishya"), a browser-based web interface with voice support, and a live analytics dashboard. Built from scratch, entirely on free tiers, as a hands-on learning project.

## What this is

optiQ LLM sits between a client and an LLM provider (Groq, free tier). Before any query reaches the LLM, it passes through two cost-saving layers:

1. **Semantic cache** — a local ChromaDB vector store checks whether a semantically similar question has been answered before. If so, the cached answer is returned instantly, with zero LLM cost. The cache includes several safeguards beyond raw similarity matching (see "Cache safety mechanisms" below): TTL-based expiry, a time-sensitive keyword bypass, a numeric entity-leak guard with per-session isolation, and curated category, antonym, negation-prefix and order/negation guards.
2. **Tiered routing** — on a cache miss, a lightweight heuristic decides whether the query needs a stronger reasoning model (code, math, long/complex prompts) or a standard one, and routes accordingly.

The same gateway serves three different front doors:
- **Bhavishya** — a rule-based Python desktop assistant (voice + text) that forwards any command it doesn't recognize to optiQ LLM instead of failing.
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
                              ├─► API key check (X-API-Key header → client_id, or 401/422)
                              │
                              ├─► Input validation (reject empty/whitespace-only/oversized prompts)
                              │
                              ├─► Rate limit check (10 requests/minute per client_id)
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
                                    (Calls Groq via an async client, awaited inside the async
                                     /chat handler — a cache hit for one client is never blocked
                                     behind another client's in-flight Groq call. Groq failures —
                                     rate limits, timeouts, connection errors, auth errors — are
                                     caught and mapped to appropriate HTTP status codes rather
                                     than crashing the request.
                                     Answer stored back into cache either way, with a timestamp;
                                     every request updates live counters — including tokens and
                                     simulated ₹ saved — both globally and per-client, exposed at
                                     /stats for the calling client)
```

## Cache safety mechanisms

Added iteratively, first after an external review (a friend's teacher + an AI critique tool), then after a live bug found through the project's own manual testing:

- **Time-sensitive keyword bypass**: prompts containing terms like "today," "current," "wait time," "status," or "deadline" skip the cache entirely, since their correct answer can change without the wording itself changing. Matched as whole words with a precompiled word-boundary regex (plus an optional plural suffix, so "statuses" and "deadlines" also match); an earlier raw-substring version had a real side effect, see issue #18.
- **TTL (time-to-live) expiry**: every cached answer is timestamped; entries older than a configurable window (6 hours by default — a placeholder pending tuning against real-world usage patterns) are treated as stale and re-answered fresh.
- **Numeric entity-leak guard**: before trusting a cache hit, both the new prompt and the originally cached prompt are scanned for ID-like tokens (a regex heuristic — 3+ digits, optionally mixed with letters). If either contains an identifier and they don't match exactly, the cache hit is rejected. This prevents User A's answer about their specific application/account ID from being served to User B, who asked a structurally identical question with a different ID. Years from 1900 to 2100, and 3-digit HTTP status codes written next to a word such as error, status or code, are *public* numbers: they must still match (a question about 429 never matches one about 500) but they do not tie the entry to one session (see issue #20).
- **Per-session isolation for identifier-bearing prompts**: if a prompt contains an ID-like token (and it matches the cached prompt's token), a cache hit is only allowed when the caller's `session_id` equals the one stored with the cached entry; a missing `session_id` never matches. Generic prompts with no identifier stay globally shared across sessions and clients, which is the whole cost-saving thesis. Years and HTTP status codes count as generic here.
- **Category-mismatch guard**: a curated word-list check for commonly-confused proper nouns that carry no digits (so the numeric guard above can't catch them) — currently covering ~20 major countries and all Indian states/UTs. Short names ("UK", "USA", "Goa") are matched as whole words only. If the new and cached prompts reference *different* members of the same category (e.g. "capital of Punjab, **India**" vs "capital of Punjab, **Pakistan**"), the cache hit is rejected even at very high similarity (0.95 in the case that surfaced this bug).

- **Antonym-pair guard**: a curated list of 315 opposite pairs (largest/smallest, open/closed, buy/sell, allowed/banned, mandatory/optional, true/false, public/private, maximum/minimum, import/export and many more). If one prompt contains one word of a pair and the other prompt contains the opposite, with neither containing both, the hit is rejected. Words are matched as whole words with common endings allowed ("largest" matches "large", "increases" matches "increase"), so "no" no longer matches inside "know".
- **Negation-prefix guard**: a regex finds words built from nine negating prefixes (`anti`, `non`, `dis`, `mis`, `il`, `im`, `in`, `ir`, `un`) plus at least 3 letters (e.g. "illegal" gives base "legal"). If one prompt contains the negated word and the other contains the bare base as a whole word, the hit is rejected. A dedicated test checks that "India" is not misread as a negated word. The list used to hold 219 prefixes, many of which negate nothing (`re`, `pre`, `over`, `mid`); on the Quora evaluation it rejected 3,563 true paraphrases to stop 718 wrong pairs, and after narrowing it rejects 80 to stop 54 (issue #20).
- **Order and negation guard**: rejects a hit when a negation or restriction word (not, no, never, without, only, except, none, neither, nor, and the common contractions) appears in only one prompt, or when the two prompts contain the same content words in a different order and both contain a relation word (is, than, before, from, to, versus). Example: "is a square a rectangle" versus "is a rectangle a square". This was the most effective guard against the trap pairs in the December evaluation.

- **Cache size cap**: the store keeps at most `MAX_CACHE_ENTRIES` answers (default 20,000, set in `.env`). When the limit is passed, the oldest entries are removed, plus 5% extra so the scan does not run on every store. Before this the cache grew without limit, which slows lookups and eventually fills the disk.

**Order of checks in `check_cache`**: time-sensitive keyword bypass → similarity threshold (0.90) → numeric-entity check → session check (private identifiers only) → category mismatch → antonym mismatch → negation-prefix mismatch → order/negation mismatch → TTL. The per-candidate checks live in one function, `_candidate_rejections`. The top 5 nearest candidates are inspected, not only the closest one, so a rejected duplicate does not hide a valid one behind it. Every guard can only turn a hit into a miss, never the reverse, so a guard bug costs money, not correctness.

**Honest limitation, stated plainly rather than glossed over**: the category-mismatch guard is a curated list, not real Named Entity Recognition — it only catches confusions among terms explicitly included. Real gaps that remain open, found through direct testing, not left as a hidden assumption:
- Countries/places outside the current list (e.g. two similarly-named smaller nations)
- **Negation beyond the fixed word lists** — the order/negation guard knows a fixed list of negation and restriction words ("not", "no", "never", "without", "only" and so on) and the prefix guard knows a fixed prefix list. Negation expressed in other words is not caught.
- **Antonyms outside the curated list** — the antonym guard only knows its 315 hard-coded pairs. In the December test, 14 of 26 antonym trap pairs used words that are not in the list (for example increase/decrease).
- Confusable entities outside geography — company names, person names, product names
- A production-grade fix for this class of problem needs either a real NER model or a verification step (e.g. asking the LLM itself whether two questions share the same answer before trusting a cache hit) — both larger undertakings than reasonable to fully close within this project's current scope. Documented here explicitly rather than silently patched category-by-category.

## Automated test suite

81 automated tests (`pytest`), covering every module in `gateway/app/`, all mocked — no live Groq calls, no real ChromaDB writes during test runs:

| Area | Tests | Approach |
|---|---|---|
| Cache safety guards (`cache.py`) | 21 | Pure function tests — numeric-entity, category-mismatch, time-sensitive-keyword (including whole-word cases: "know" and "deliver" not flagged, plurals flagged, "lives" pinned as a documented false positive), antonym and negation-prefix guards; real bug scenarios (e.g. the Punjab India/Pakistan case) plus edge cases (case-insensitivity, short digit tokens) |
| `check_cache` / `store_in_cache` (`cache.py`) | 9 | ChromaDB and the embedding model fully mocked via `pytest-mock`. Includes 4 session-isolation tests for identifier-bearing prompts |
| `/chat`, `/stats` endpoints (`main.py`) | 16 | FastAPI `TestClient`, with `check_cache`/`ask_groq`/`store_in_cache` mocked at the `app.main` import site. Includes auth tests (missing `X-API-Key` → 422 from FastAPI's own required-header validation, invalid → 401 from `verify_api_key`), a per-client rate-limit test, a per-client stats-isolation test, and a `caplog` test that a failed auth is logged without leaking the key |
| Routing heuristic (`router.py`) | 4 | Pure function tests, no mocking needed |
| Groq client (`llm_client.py`) | 2 | Async client, run via `pytest.mark.asyncio` — the real `.create()` call is mocked; `unittest.mock` auto-detects the target is async and substitutes an `AsyncMock` |
| Embeddings (`embeddings.py`) | 2 | Run against the real model — verifies output shape and that vectors are properly normalized |
| Order and negation guard (`cache.py`) | 11 | Pure function tests: reordered pairs ("a square is a rectangle"), negation words, and paraphrases that must still hit |
| Cache size cap and prefix list (`test_cache_limit_and_prefixes.py`) | 6 | Throwaway in-memory collection with a limit of 20: the store never exceeds it, the oldest entries go first, nothing is removed below the limit; the 9 negating prefixes still fire and `re`, `pre`, `over` no longer do |
| December 2026 fixes (`test_december_fixes.py`) | 10 | Pure function tests: whole-word country, antonym and negation matching, public years and HTTP codes, private identifiers still session-bound, router false positives ("class 12") |

Run with:
```bash
cd gateway
pytest -v
```

**Real findings from building this suite:**
- **Rate-limiter state leaks between tests.** slowapi's counters are in-process memory, and `/chat` allows 10 requests/minute per client. Most endpoint tests share one key, so a suite that grows past ~10 `/chat` calls would start failing with 429s for reasons unrelated to what each test checks. `tests/conftest.py` now has an autouse fixture calling `limiter.reset()` before every test. Before relying on it, `reset()` was verified with a standalone script: the 11th call returned 429, and the next call after `reset()` returned 200. Note: a single passing run does not prove the fixture is active (it would pass with or without it while the suite is small), so the fixture is a safety net rather than something a test currently depends on.
- **The older endpoint tests used to depend on a real `.env` (fixed).** `AUTH_HEADERS` hardcodes `testkey123`, which only existed because `API_KEYS_JSON` was set in the developer's local `.env`; on a clean machine the suite could not even import (the Groq client refused to start without a key). `tests/conftest.py` now sets test-only values for `API_KEYS_JSON` and `GROQ_API_KEY` before the app is imported. Verified by running the full suite in a fresh virtual environment with no `.env` file.
- **Suite runtime varies a lot.** Measured runs ranged from 12.2s (first, cold run) to 0.5s (warm). Any single number quoted for the suite's speed is only meaningful with that cold/warm distinction attached.
- Importing `cache.py` triggers real ChromaDB client creation and embedding model load at module level — even fully-mocked tests pay this cost once per test session (~20-90s before the ONNX switch below; a cleaner long-term fix would be lazy-loading these via dependency injection).
- Pytest's default test discovery picked up root-level manual scripts (`groq_test.py`, etc.) that fire real, unmocked API calls at import time — these aren't test files, they're debug scripts left in the repo root. Fixed with a `pytest.ini` scoping discovery to `tests/` only.
- Writing a test for the numeric-entity-leak guard surfaced a real edge case: "Mumbai, India" vs "Delhi, India" initially looked like it should *not* be a category mismatch (same country), but Delhi is itself a Union Territory in the guard's state list — so the guard correctly flags it as a mismatch. The guard was right; the first draft of the test was wrong.
- Adding per-client authentication meant every existing `/chat`/`/stats` test suddenly needed an `X-API-Key` header, or they'd fail with `422` regardless of what they were actually testing. Worth calling out: before this was fixed, tests like "rejects oversized prompt" could in principle pass for the wrong reason (missing-header `422` masking as validation-error `422`) if the header had been left off. Fixed by adding a shared `AUTH_HEADERS` constant used across all endpoint tests.
- Migrating `ask_groq` to an async function initially broke its two dedicated tests with `TypeError: 'coroutine' object is not subscriptable` — calling an async function without `await` returns an unstarted coroutine object, not its result. Fixed by marking both tests `@pytest.mark.asyncio` and awaiting the call. Separately, the endpoint-level tests that mock `ask_groq` through `app.main` needed no changes at all — `unittest.mock` detected the patched target was now async and transparently used an `AsyncMock`.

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
- All tests pass unchanged after the swap — same function signature (`embed_text(text: str) -> list[float]`), same normalization behavior, verified explicitly by test

## Per-client authentication

`/chat` and `/stats` were previously open to anyone who could reach the server — no identity, no per-client accountability. Added API-key based authentication (not full user accounts/login — this is a gateway service, not something an end user should need to log into just to ask a question):

- Keys live in `.env` as a single JSON string (`API_KEYS_JSON`), mapping each key to a `client_id` — e.g. `{"testkey123":"org_acme"}`. Kept out of `.env.example` and out of git, consistent with how `GROQ_API_KEY` is already handled.
- A FastAPI dependency (`app/auth.py`, `verify_api_key`) reads the `X-API-Key` header, looks it up, and either returns the matching `client_id` or raises `401`.
- **Real finding**: a *missing* header and an *invalid* header return different status codes — `422`, not `401`, when the header is absent entirely. This isn't a bug; FastAPI's `Header(...)` marks the parameter as required and rejects the request during its own validation, before `verify_api_key` ever runs. `401` only fires when a header is present but doesn't match a known key. Both paths are covered by dedicated tests.

**Design decision — stats attribution vs. cache sharing, kept deliberately separate.** The first instinct was to scope the *cache* itself per client, but that would undermine the project's core cost-saving thesis: a generic question asked by one client being answered instantly for another client is the actual source of savings. So:
- **The semantic cache stays fully shared** across all clients, exactly as before — unaffected by this change.
- **Only stats attribution is per-client.** The in-memory `stats` dict is now `{"global": {...}, "by_client": {client_id: {...}}}`; every request increments both the global bucket and the calling client's bucket. `/stats` returns only the caller's own bucket — a client can see its own usage, not anyone else's. The `global` bucket is kept (not yet exposed) so a future admin/all-clients view doesn't lose historical data collected before that feature exists.

**Verified manually**, beyond the automated tests: two different API keys (`testkey123`, `testkey456`) hitting `/chat` independently produced fully isolated `/stats` buckets — no cross-contamination of counts between clients.

**Known limitation**: `stats` is an in-memory Python dict — it resets to zero on every server restart or `--reload` trigger, unlike the ChromaDB cache which persists to disk. Fine for local demo/dev use; a real deployment would need this backed by a real store (ties into the "structured logging/observability" roadmap item below).

## Per-client rate limiting

`/chat` was limited to 10 requests/minute per **IP** (slowapi's `get_remote_address`). That has two failure modes once clients are authenticated: two clients behind the same IP share one quota, and one client spread across several IPs gets several quotas. The limiter key is now the authenticated `client_id`.

**The design question, answered by experiment rather than assumption.** slowapi's `key_func` only receives the `request`, while `client_id` is produced by a FastAPI dependency (`Depends(verify_api_key)`). Whether that works depends on which runs first, the dependency or the limiter decorator's wrapper. Instead of guessing, a standalone script (`gateway/test_limiter_order.py`, a tiny FastAPI app with print statements in the dependency, the `key_func` and the endpoint) showed the order on every request:

```
DEP RAN -> KEY_FUNC RAN -> ENDPOINT RAN        (requests 1 and 2)
DEP RAN -> KEY_FUNC RAN                        (request 3: 429, endpoint never ran)
```

FastAPI resolves dependencies before calling the endpoint, and slowapi's wrapper lives *inside* that call, so the dependency has already run by the time `key_func` does. `verify_api_key` therefore stores `request.state.client_id`, and `get_client_key` in `main.py` reads it.

**Verified live, not just in tests:** with two real keys against the running server, `testkey123` got `200` for requests 1-10 and `429` on the 11th, and `testkey456` got `200` immediately afterwards. An automated version, `test_chat_rate_limit_is_per_client`, patches `API_KEYS` and checks the same behaviour with a mocked cache.

**Known limitations, stated plainly:**
- **Invalid or missing keys are not rate limited.** They fail inside the dependency (401/422), so the limiter's wrapper never runs. The upside is that junk keys cannot create junk buckets; the downside is that brute-force guessing of API keys is not throttled by this mechanism. A separate mechanism (for example an IP-based limit applied only to failed auths) would be needed.
- **No-`client_id` fallback is a shared bucket.** If a request ever reached the limiter without a `client_id`, `get_client_key` returns the literal string `"NOT SET"`, and all such traffic would share one bucket. Not reachable today (both endpoints are authenticated), but it would matter if an unauthenticated endpoint were ever rate limited.
- **Only "different clients, same IP" was tested live.** "One client across many IPs" is covered by design (the key is no longer the IP) but was not exercised with multiple real IPs.
- **Counters are in process memory.** With several workers or instances each would keep its own counters, so the effective limit would be multiplied. Needs a shared store such as Redis.

## Failed-auth logging

A request with a wrong API key used to produce only a bare `401` line from uvicorn, with no record of who tried or how often. `verify_api_key` now logs a `WARNING` through Python's standard `logging` module on every 401:

```
2026-10-10 11:56:49,967 WARNING app.auth: Failed auth attempt from ip=127.0.0.1, key_length=8
```

- **Only the client IP and the key's length are logged, never any character of the key.** Even a short prefix of a rejected key can reveal how close a guess was to a valid one, and logs are usually less protected than `.env`.
- `request.client` can be `None` behind some proxies, so the IP falls back to `"unknown"`.
- `logging.basicConfig(level=INFO, ...)` was added in `main.py` so application loggers share one timestamped format under uvicorn.
- **Verified both ways:** a wrong key produced the warning; a valid key produced none. A `caplog` test asserts that the warning fires and that the guessed key string never appears in the captured log text.

**Limitation:** this makes brute-force attempts *visible*, it does not stop them (see the rate limiting section above: the dependency fails before the limiter runs). Logs are also written to the terminal only. Persistent, structured log files remain on the roadmap.

## Async Groq client (event-loop blocking fix)

`/chat` is defined `async def`, which only delivers FastAPI's concurrency benefit if every I/O call inside it is actually awaited. It wasn't: `ask_groq()` used the synchronous `Groq` client and was called with no `await`. A synchronous network call made from inside an async function still blocks — it doesn't become non-blocking just because the surrounding function is `async def`. Every real Groq call (hundreds of ms to several seconds) froze the entire event loop, so the server could not serve *any* other request in that window — not even an instant cache hit for a completely different client.

**The fix:** switched `llm_client.py` from `Groq` to `AsyncGroq`, made `ask_groq()` `async def`, and awaited the `.create()` call. Added `await` at the single call site in `main.py`. Verified the async client against the real API with a small standalone script (`test_async_groq.py`, kept in the repo alongside the existing `groq_test.py` debug script, both excluded from pytest by `pytest.ini`) before touching the real module.

**Measured proof, not just a theoretical fix:** fired a slow prompt (guaranteed cache miss, real Groq call) and a cache-hit prompt back-to-back, concurrently. The slow request measured **3.99s**; the cache-hit request, running while the slow one was still in flight, completed in **0.026s**. Before the fix, the cache hit would have queued behind the slow request's blocking call.

## Repo structure

```
ecollm-proxy/
├── .github/workflows/tests.yml  # runs the test suite on every push and pull request
├── gateway/                  # FastAPI cost-optimization gateway
│   ├── app/
│   │   ├── main.py           # /chat, /stats, /ui — routing, rate limiting, validation, error handling, financial analytics
│   │   ├── auth.py           # API-key → client_id mapping, verify_api_key FastAPI dependency, failed-auth logging
│   │   ├── embeddings.py     # fastembed (ONNX) wrapper around all-MiniLM-L6-v2
│   │   ├── cache.py          # ChromaDB semantic cache + TTL, keyword bypass, entity and wording guards
│   │   ├── llm_client.py     # Async Groq API client, standard/heavy model selection
│   │   ├── router.py         # keyword heuristic: does this prompt need the heavy model?
│   │   └── seed.py           # fills the cache with generic questions for the demo
│   ├── tests/                # pytest suite — 81 tests across all modules above
│   │   ├── conftest.py       # autouse fixture: resets the rate limiter before every test
│   │   ├── test_december_fixes.py  # tests for the December 2026 fixes
│   │   └── test_cache_limit_and_prefixes.py  # cache size cap and narrowed prefix list
│   ├── static/
│   │   └── index.html        # end-user web UI, browser voice input/output, live cost dashboard
│   ├── data/chroma_db/       # persisted vector store (gitignored)
│   ├── eval/
│   │   ├── eval_dataset.csv  # 47 hand-written prompts across 3 categories
│   │   ├── run_benchmark.py  # runs the eval set through /chat, records results
│   │   ├── results_run3_final.csv  # benchmark output used in the write-up
│   │   └── archive/          # earlier runs, kept as evidence (run 1 predates the column fix)
│   ├── bench/                # end-to-end latency benchmark (needs a Groq key): run_models.py, latency.csv, 4_latency.png
│   ├── experiments/          # standalone scripts used to design fixes (excluded from pytest)
│   │   ├── test_async_groq.py      # verifies AsyncGroq against the real API
│   │   ├── test_limiter_order.py   # proves FastAPI runs Depends before slowapi's key_func
│   │   ├── test_keyword_match.py   # designed the whole-word keyword fix before touching cache.py
│   │   └── test_entity_similarity.py
│   ├── dashboard.py          # Streamlit dashboard: live gateway stats + historical results
│   ├── demo.sh               # one-command demo start (Git Bash)
│   ├── warmup.py, seed_prompts.txt, faq.md   # demo cache seeding and FAQ mode
│   ├── .env.example
│   ├── pytest.ini            # scopes test discovery to tests/, avoiding manual debug scripts
│   └── requirements.txt
│
├── benchmarks/                # offline evaluation of cache and router (no API key needed), see benchmarks/README.md
│   ├── out_before/, out_after/  # graphs and CSVs before and after the December fixes
│   └── *.py, traps.csv        # scoring, workload, scaling and router scripts; 220 AI-written trap and paraphrase pairs
│
├── assistant/                 # Bhavishya - rule-based voice/text assistant
│   ├── bhavishya.py            # wake-word + typed commands, falls back to optiQ LLM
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
cp .env.example .env              # paste your Groq key, and set API_KEYS_JSON for client access
uvicorn app.main:app --reload
```

Requests to `/chat` and `/stats` must include a valid `X-API-Key` header matching an entry in `API_KEYS_JSON`; missing the header returns `422`, an unrecognized key returns `401`.

**Running the tests:**
```bash
cd gateway
pytest -v
```

**Web UI:** with the gateway running, visit `http://127.0.0.1:8000/ui`. Voice input/output uses the browser's Web Speech API — works in Chrome and Chromium-based browsers. The departure board shows live query counts, cache hit rate, routing breakdown, and simulated cost savings (tokens and ₹). The UI sends a fixed demo API key by default (see `Per-client authentication` above) — fine for local/demo use, not something to ship as-is to production.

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

optiQ LLM is **not currently deployed anywhere**, so there is no live link to try. The repository is public and the system runs locally by following the setup steps above. Free-tier deployment was attempted on two platforms, and each attempt failed for a reason that follows from how the gateway is built. The observations below are the author's; the explanations are likely causes, not confirmed results.

| Platform | What was observed | Reading of the cause |
|---|---|---|
| Render, first attempt | The build succeeded (after fixing a dependency conflict, incident #7), but the running service was killed for exceeding the 512 MB free-tier memory limit. | `torch`, `sentence-transformers` and `chromadb` loaded together. Fixed by moving the embeddings to ONNX (218.1 MB at import, see "Deployment memory fix" above). |
| Render, most recent attempt | The service ran, but each time the site was used again after being left alone, the application had restarted and the cache was empty. | Likely cause: the free instance restarts or sleeps when idle and its storage is not persistent, so the ChromaDB cache on local disk and the in-memory statistics and rate counters were lost. The exact cause has not been confirmed from the platform logs. |
| Vercel | The core caching layer did not work, so the service could not do what it is built for. | Serverless functions are short-lived and stateless, with no durable local disk or in-process memory between requests, so a ChromaDB cache and in-memory counters cannot persist. Without the cache the service is only a router in front of Groq. This is a mismatch with the design, not a configuration slip. |

The cache is the central feature of the project, so a host that cannot keep it makes a deployment pointless. A working deployment will need either a single always-on instance with a persistent disk, or an external vector store, together with a shared store for statistics and rate-limit counters. None of these options has been tried yet, and no number in this README comes from a deployed service.

## Security note

`/chat` and `/stats` require a valid `X-API-Key` header, mapped to a `client_id` (see "Per-client authentication" above). `/chat` is rate limited to 10 requests/minute **per client** (see "Per-client rate limiting"), as a second, independent layer against abuse of the free Groq quota. Failed authentication attempts are logged with IP and key length (see "Failed-auth logging").

This is still not full production security:
- **Keys are plaintext in `.env`**, not hashed, and not rotatable or revocable without a redeploy. There is no key-issuance flow.
- **The demo web UI ships a hardcoded key** that anyone can read in dev tools.
- **Failed auths are logged but not throttled**, so key guessing is observable but not blocked.
- **All state is in-process memory**: the stats dict and the rate limiter's counters reset on restart and would not be shared across multiple workers or instances.
- The semantic cache is shared across all clients by design (see "Per-client authentication"). That preserves the cost-saving value of the project; the entity-leak and category-mismatch guards mitigate the worst cases of cross-client leakage on identifier-bearing prompts.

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

**9. Cache safety gaps identified by external review, not internal testing.** A structured critique (a friend's teacher + an AI review tool) identified real weaknesses the project's own benchmark hadn't surfaced: no protection against serving one user's identifier-specific answer to another, no expiry for time-sensitive answers, and no cost figures visible in the live UI. All three fixed and verified. **Lesson:** a project's own test suite reflects what its author thought to test for; an external, adversarially-minded review consistently finds a different, often more security-relevant class of issue.

**10. A "the fix broke everything" report that was actually the fix working correctly.** After adding the numeric entity-leak guard, a test showed every question failing to hit the cache. Isolated the cause through progressively narrower tests before finding the core logic was correct — the specific test case (two prompts with *different* ID numbers) was supposed to miss, by design. **Lesson:** when a fix appears to break something, isolate each layer before assuming the new code is wrong.

**11. A live, real false-positive cache hit found through manual use, not the benchmark suite.** During ordinary testing (unrelated to the eval dataset), "what is capital of punjab india" and "what is the capital of punjab pakistan" scored 0.95 similarity and the cache incorrectly returned "Chandigarh" for both — despite the numeric entity-leak guard, since neither prompt contained digits. This is a direct, live instance of the exact threshold-overlap risk the project's own benchmark had already predicted in the abstract, now demonstrated concretely with a genuinely wrong, embarrassing answer. Fixed with a curated category-mismatch guard covering countries and Indian states/UTs (see "Cache safety mechanisms" above), with the guard's real remaining gaps (negation, antonyms, out-of-list entities) documented rather than assumed closed. **Lesson:** a benchmark dataset, however well designed, only tests what its author thought to include — ordinary, unscripted use of a finished system continues to surface real failure modes a fixed test suite won't catch, and finding one late is far better than a user finding it first.

**12. Pytest's default discovery picked up manual debug scripts with live API calls.** Running `pytest` from the project root collected `groq_test.py` — a manual script, not a test file — which fired a real (and in this case failing) Groq API call during test *collection*, before any actual test ran. Fixed by adding a `pytest.ini` that scopes discovery to `tests/` only. **Lesson:** filename conventions (`*_test.py`) that look like a safe pattern can accidentally sweep up unrelated scripts once a real test suite exists alongside them.

**13. `/chat` crashed with a 500 when a client omitted `session_id`.** `store_in_cache()` passed `session_id` straight into ChromaDB's `metadatas` dict. Since `session_id` is optional in the API contract (`ChatRequest.session_id: str | None = None`), omitting it means Python passes `None` — and ChromaDB's metadata only accepts `str`/`int`/`float`/`bool`, so any `None` value raised `TypeError: argument 'metadatas': Cannot convert Python object to MetadataValue`, surfacing as an unhandled `500`. This had gone undetected because the automated tests mock `store_in_cache` entirely (never touching real ChromaDB), and the browser UI always sends a real UUID from `localStorage` — it only showed up testing the raw API directly with `curl`, deliberately omitting the optional field. Fixed by falling back to an empty string (`session_id or ""`) before the value reaches ChromaDB; separately checked that `check_cache()`'s session-matching logic never treats an empty string as a valid match against a real session ID, so the fix doesn't introduce a new false-match bug. **Lesson:** a field marked optional in a Pydantic model is only actually safe to omit if every downstream consumer of that field has been checked against receiving `None` — "optional in the schema" and "safe to omit everywhere it's used" are not the same guarantee.

**14. `/chat` being `async def` did not make the Groq call non-blocking.** `ask_groq()` used the synchronous `Groq` client, called with no `await`, inside the async `/chat` handler. A blocking network call doesn't become non-blocking just because the function wrapping it is declared `async def` — the entire event loop froze for the duration of every real Groq call (hundreds of ms to several seconds), during which the server could not serve any other request, including an instant cache hit for a completely different client. Found by reasoning through what `async def` actually guarantees (nothing, unless every I/O call inside is awaited), not by observing a failure in normal use — single-user local testing never surfaces this, since there's no second request competing for the blocked event loop. Fixed by switching to `AsyncGroq` and awaiting the call (see "Async Groq client" above). Verified with a concurrency test, not just a passing test suite: a slow Groq call (3.99s) and a concurrent cache-hit request (0.026s) were fired back-to-back, and the cache hit completed immediately rather than queuing behind the slow request. **Lesson:** `async def` is a syntax requirement for using `await`, not a guarantee of concurrency by itself — a synchronous call anywhere inside an async function blocks exactly as it would outside one, and this class of bug is invisible under single-request manual testing.

**15. A 429 alone does not prove which bucket is being counted.** While wiring the rate limiter to `client_id`, the first standalone run returned a 429 on the third request and looked like success, but that would have happened even if every request had landed in one shared `"NOT SET"` bucket, because the `key_func` could have run before the dependency set `client_id`. Only the print order (`DEP RAN` before `KEY_FUNC RAN`) and then the printed key value (`KEY_FUNC RAN -> alice` / `-> bob`) proved the design. A later run also showed output with no `->` in it at all: the server was still running the old file, because it had not been restarted after the edit. **Lesson:** a test result is only evidence for the thing it distinguishes. If two different hypotheses would produce the same output, the output proves neither. And always confirm the running process is actually running the code you just edited.

**16. Invalid API keys were invisible and sit outside the rate limiter.** A wrong key returned `401` with no log entry, and (found while building #15) it never reaches the limiter at all, since the dependency raises first. Added failed-auth logging (IP and key length only, never key characters), verified by a `caplog` test that asserts the guessed key never appears in log text. **Lesson:** logging a rejected credential is itself a leak risk; decide what is safe to record before writing the log line. Logging also only gives visibility, it does not give protection.

**17. `logging.basicConfig(level=INFO)` made a third-party library start printing.** Right after enabling application logging, the terminal began showing `INFO httpx: HTTP Request: POST https://api.groq.com/...` for every Groq call. `basicConfig` configures the *root* logger, so INFO messages from every library (here `httpx`, used inside the Groq SDK) now propagated into the app's output. Harmless today (no secret in the URL), but a library's INFO line could contain something sensitive tomorrow. Fixed by pinning `logging.getLogger("httpx")` to `WARNING`. Observed: the line appeared before the fix and was absent after for a fresh prompt. **Lesson:** turning on logging globally changes what *every* dependency is allowed to say, not just your own code.

**18. The time-sensitive keyword check was a raw substring match, so ordinary prompts bypassed the cache (fixed).** `_is_time_sensitive` tested `keyword in prompt.lower()` against a list that includes `"now"`, `"live"` and `"status"`. Run against copies of the real list and function: "what do you **know** about photosynthesis" and "explain **know**ledge graphs" match `"now"`, and "how do I **deliver** a package" matches `"live"`, so none of them could ever be served from the cache, which defeats the purpose of a cost-saving cache for a very common phrasing. Separately, `"status"` means identifier-style prompts such as "what is the status of application 12345" bypass the cache *before* the numeric-entity and session checks run, so those guards see fewer real prompts than the code suggests. Both effects are safe (a bypass can only cause a miss, never a wrong hit) but they cost savings and hide guard behaviour. **Fix (done):** the check is now a precompiled word-boundary regex, `\b(...)(?:e?s)?\b`, built once at import from the same keyword list. It was designed in a standalone script (`test_keyword_match.py`) before touching `cache.py`, and the script caught two things. First, a plain `\bstatus\b` misses the plural "statuses", which would turn a time-sensitive prompt into a cacheable one. That is a worse failure than the false positive being fixed (a wrong hit costs correctness, a miss only costs money), so an optional plural suffix was added. Second, my first plural test case, "what are the deadlines this week", passed for the wrong reason: "this week" is itself a keyword, so the case never exercised the plural. A prompt with no other keyword was needed. **Accepted trade-off:** the plural suffix also matches "lives", so "how many lives does a cat have" still bypasses the cache (one extra LLM call, never a wrong hit); this is pinned by its own test. Verified against the real module: "know" and "deliver" no longer bypass, "statuses" and "current" still do. Four tests were added (54 total). **Lesson:** a safety filter built from substring matching on short English words has false positives you will not see in a test suite that only uses the examples you thought of, and a test case can pass for a reason other than the one you meant to test.

**19. The wrong virtualenv was active, and `which python` did not reveal it.** The repo has two venvs (`ecollm-proxy/venv` at the root and `ecollm-proxy/gateway/venv`). In one session, `which python` looked plausible but the root venv was active, so installed packages appeared to be "missing". `python -c "import sys; print(sys.prefix)"` is the check that shows the environment actually in use. Also, `which pip` can resolve to the Windows Store stub, so `python -m pip` is used instead. **Lesson:** verify an environment with the interpreter's own answer (`sys.prefix`), not with the path of a shim on `PATH`.

**20. Scoring the guards on 404,288 labelled question pairs found three defects the unit tests could not (fixed).** Unit tests only use examples the author thought of. Running the real guard code over the public Quora Question Pairs set, and counting for each guard how many true paraphrases it rejected against how many wrong pairs it stopped, exposed: (a) `_extract_confusable_terms` was defined twice in `cache.py`, and the second definition silently overrode the first, so the whole-word handling of short names ("UK", "USA", "Goa") never ran; (b) the antonym and negation-prefix guards matched raw substrings, the same flaw as issue #18 in another place; (c) years such as 2018 and HTTP status codes such as 429 counted as private identifiers, so identical questions from different users missed the cache, which pushed the developer-documentation workload below plain exact matching. After the fixes, true hits on the Quora pairs at threshold 0.90 rose from 35.04% to 37.77% while false hits rose from 5.18% to 5.48%, and the share of served hits that were wrong slipped from 20.2% to 19.9%. The fixes were chosen after seeing where the guards lost hits on Quora, so that gain is partly tuned to that set. **Lesson:** measure each guard's cost (true hits lost) as well as its benefit (wrong hits stopped), and measure it on data you did not write.

**21. The router sent only a small share of complex prompts to the heavy model, and a classifier that looked better was worse.** On 48 AI-written complex prompts the keyword router chose the heavy model for 5 (10%); on 25 fresh prompts, 4 (16%). It also sent plain English such as "class 12" to the heavy model. Revised patterns reach 47 of 48 on the first set (which was used to design them) but only 10 of 25 on the fresh set (68% accuracy, one false heavy). A classifier on the existing embedding scored 94% on the fresh prompts, but run on a random sample of 4,000 real Quora questions it would have sent about 30% of them to the heavy model (the keyword patterns, tested on a separate sample of 20,000 real Quora questions, send 0.58%), because the simple training prompts were easier than real traffic; it was not adopted. These prompt sets are small and AI-written. **Lesson:** a model that scores well on prompts you wrote can still fail on real traffic; check it on real data before trusting the number.

**22. A successful build is not a successful deployment.** The first Render attempt built but was killed for exceeding 512 MB, and the ONNX switch fixed that (issue #8). Later attempts showed a second mismatch: a semantic cache needs state that outlives a single request, and neither Vercel (serverless, stateless) nor the free Render instance (restarts or sleeps when idle, no persistent storage) provided it, so the cache was empty or never worked (see "Deployment status"). The observations are the author's; the causes are likely explanations, not confirmed from platform logs. **Lesson:** check memory and statefulness against the hosting model before choosing a host.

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

Of 8 code/math prompts, 5 correctly routed to the heavy model; 3 (linked-list/stack prompts without explicit math/algorithm keywords) fell through to the standard model. **Lesson:** keyword/length heuristics catch prompts naming algorithms explicitly but miss conceptually complex prompts phrased in plain language. A larger check in December 2026 (issue #21) found the same weakness and measured it.

### A note on cross-category cache hits during benchmarking

Two rows in later categories registered as cache hits against near-duplicates asked earlier in the *same* run, despite belonging to a different intended test category. Not a bug — the cache has no concept of dataset category boundaries. **Lesson:** eval datasets need full-corpus awareness, not just adjacent-pair awareness.

## December 2026 evaluation

An offline evaluation of the cache decision and the router. It needs no model API key. Scripts, data and graphs are in `benchmarks/` (see `benchmarks/README.md`); the latency measurement is in `gateway/bench/`.

**Data.** All 404,288 pairs of the public Quora Question Pairs set (labels are noisy), plus 220 AI-written pairs: 120 paraphrases and 100 look-alike traps (country and state swaps, antonyms, negation, word order, numbers and IDs, near-topic questions). The same embedding model and guard code as the gateway were used, and the scorer was checked to agree with `check_cache()` on every trap pair. A *true hit* is a same-answer pair served from the cache; a *false hit* is a different-answer pair served from it. Each pair was scored against a single cached entry, and cache expiry was not exercised.

**Cache decision at threshold 0.90** (brackets: 95% confidence intervals)

| Measure | Before fixes | After fixes |
|---|---|---|
| Quora, true hits (149,263 same-answer pairs) | 35.04% [34.80–35.28] | 37.77% [37.52–38.01] |
| Quora, false hits (255,025 different pairs) | 5.18% [5.09–5.26] | 5.48% [5.39–5.57] |
| Quora, wrong share of served hits | 20.2% | 19.9% |
| Trap pairs, true hits | 101 of 120 | 103 of 120 |
| Trap pairs, false hits | 11 of 100 | 11 of 100 |

What each guard did on Quora, among the 80,620 pairs with similarity of at least 0.90 (each guard counted on its own, so one pair can be rejected by several guards):

| Guard | True pairs rejected (before / after fixes) | Wrong pairs stopped (before / after) |
|---|---|---|
| Time-sensitive bypass | 3,294 / 3,294 | 641 / 641 |
| Numeric ID | 611 / 611 | 716 / 716 |
| Session | 2,085 / 672 | 330 / 103 |
| Country and state | 724 / 669 | 500 / 480 |
| Antonym | 108 / 82 | 139 / 148 |
| Negation prefix (219-prefix list) | 3,563 / 235 | 718 / 66 |
| Order and negation | 2,357 / 2,357 | 947 / 947 |

The fixes changed three of these: the session guard now treats years from 1900 to 2100 and HTTP status codes as public, and the antonym and negation-prefix guards match whole words. The negation-prefix guard still rejected more true pairs than wrong ones, so its list was then cut from 219 prefixes to the 9 negating ones: it now rejects 80 true pairs and stops 54 wrong ones, and Quora true hits moved from 37.77% to 37.85% (+116 pairs, within the confidence interval) with 8 more wrong hits (5.48% false hits either way). The trap-pair results did not change. This is a cleaner guard, not a large gain. Without any guard, the trap pairs give 35 false hits out of 100, so the guards cut the traps by about two thirds. On general Quora questions, though, the guards are no better than a stricter threshold: no guards at threshold 0.910 gives 38.4% true and 5.5% false hits. The guards help against word-swap and negation traps; they do not replace a verification step. The 0.90 threshold was set as a conservative default before this sweep and is a reasonable trade-off, not a proven optimum (with guards, 0.85 doubles the Quora false-hit rate and 0.95 cuts trap true hits from 85.8% to 40.0%).

**Synthetic workloads** (300 queries each, 30 random streams, ± is the 95% range). Question popularity and the share of one-off questions are assumptions, so these are not measured traffic.

| Workload | Hit rate before | Hit rate after | Exact-match only |
|---|---|---|---|
| Course FAQ bot | 54.4% ± 0.9 | 54.4% ± 0.9 | 52.6% ± 0.9 |
| Developer docs | 29.3% ± 1.0 | 31.5% ± 0.8 | 31.2% ± 0.8 |
| General chat | 3.6% ± 0.4 | 3.7% ± 0.4 | 2.5% ± 0.4 |

Semantic matching added only about 1 to 2 percentage points over exact matching. No wrong hits occurred in the FAQ and documentation streams (0 of 4,899 and 0 of 2,835 hits); general chat had 3 wrong among 334.

**Latency, end to end through the gateway** (one Windows machine, one session, Groq free tier, `gateway/bench/`)

| Path | Runs | p50 | p95 |
|---|---|---|---|
| Cache hit | 49 | 42.5 ms | 93.4 ms |
| Standard route (gpt-oss-20b) | 50 | 1.30 s | 2.30 s |
| Heavy route (gpt-oss-120b) | 49 | 5.08 s | 7.34 s |

The two model routes received different prompts with very different answer lengths, so they are not a direct model comparison. One heavy request that timed out is excluded.

**Lookup cost** (single-core cloud machine, up to 60,000 cached questions): a whole cache lookup took a median of 4.7 ms at 100 entries and 12.1 ms at 60,000 (p95 16.3 ms). A miss therefore adds roughly 5 to 12 ms to a model call of over a second. A run to 100,000 entries failed because of an indexing error in the test script and was not repeated.

**Many simultaneous users, cache hits only** (single-core cloud machine, client and server sharing that one core, 600 requests per level, 300 cached entries, no errors; `benchmarks/concurrency_bench.py`)

| Users | p50 | p95 | p99 | Requests per second |
|---|---|---|---|---|
| 1 | 10.3 ms | 12.6 ms | 13.4 ms | 95.3 |
| 10 | 101.7 ms | 118.4 ms | 147.6 ms | 97.9 |
| 50 | 518.5 ms | 565.4 ms | 631.5 ms | 95.4 |
| 100 | 1,047.6 ms | 1,361.5 ms | 1,547.0 ms | 88.3 |

Throughput stays near 95 requests per second while latency grows with the number of users. The cache lookup (embedding plus vector search, about 10 ms of CPU) runs inside the async request handler, so requests queue behind each other. This is a limit of the single-process design. Whether moving the lookup to a worker thread helps on a multi-core machine has not been tested. These absolute times are for the cloud machine, not the machine used for the latency table above.

**Limits.** The evaluation was run with AI assistance (see "AI assistance" above). Trap pairs, workload questions and router prompts are AI-written; the Quora labels are noisy; PAWS was not used; the router sets are small (see issue #21).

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
- [x] Automated pytest suite (81 tests, covers every module; the guard and router tests need no mocks)
- [x] Groq API failure handling (rate limit, timeout, connection, auth, server errors → mapped HTTP statuses)
- [x] Input validation (empty, whitespace-only, oversized prompts)
- [x] Free-tier memory fix (PyTorch → ONNX embedding runtime, 218.1 MB measured)
- [x] Per-client authentication for production-grade abuse protection (API-key based, per-client stats attribution, shared cache preserved)
- [x] Async Groq client — fixed event-loop blocking so a slow Groq call no longer stalls other clients' requests (measured: 3.99s blocking call vs 0.026s concurrent cache hit)
- [x] Per-client rate limiting (limiter keyed on `client_id`; dependency-vs-limiter order proven with a standalone script; live-tested with two keys)
- [x] Failed-auth logging (IP + key length only, covered by a `caplog` test)
- [x] Automated test for per-client stats isolation
- [x] Large offline evaluation (404,288 Quora pairs, 220 trap and paraphrase pairs, synthetic workloads) with confidence intervals; scripts in `benchmarks/`
- [x] End-to-end latency distribution measured (about 50 runs per route)
- [x] Fixed the three defects that evaluation found (duplicate function, substring matching in guards, years and HTTP codes treated as private IDs)
- [ ] Working deployment: an always-on instance with a persistent disk, or an external vector store plus a shared store for counters (the Render and Vercel attempts failed, see Deployment status)
- [ ] Throttle failed auth attempts (logged today, not limited)
- [x] Older endpoint tests independent of the real `.env` (test-only keys set in `tests/conftest.py`)
- [ ] Shared state store (e.g. Redis) for stats and rate-limit counters; ChromaDB is also embedded/single-instance, so multiple workers or instances are not supported yet
- [ ] LLMLingua prompt compression (Phase 2)
- [ ] Per-category TTL tuning (currently one global 6-hour value)
- [ ] Multilingual support — scoped, not yet built into the web UI
- [x] Curated antonym-pair guard and negation-prefix guard
- [ ] General (non-curated) negation/antonym protection (standalone "not"/"no" are covered by a fixed word list; paraphrased negation and antonyms outside the 315 pairs are not)
- [ ] Verification step for borderline cache hits (similarity 0.85 to 0.92)
- [ ] Labelled prompts from real use to train and test the router
- [ ] Extend the antonym list (14 of 26 antonym trap pairs use words it lacks)
- [x] Whole-word matching for the time-sensitive keyword bypass (word-boundary regex with optional plural suffix; "lives" remains an accepted false positive)
- [x] Per-session cache isolation for identifier-bearing prompts (generic prompts intentionally stay globally shared)
- [ ] Structured logging/observability (only `/stats` exists; no log files for post-hoc debugging; also needed to make per-client stats survive a server restart)
- [ ] Admin/all-clients stats view (the `global` bucket already exists internally, not yet exposed via any endpoint)
- [ ] Real API-key issuance/rotation/revocation flow (currently a flat list in `.env`)
- [ ] Consistent type hints across files
- [x] GitHub Actions workflow runs the tests on every push and pull request (`.github/workflows/tests.yml`; its first run on GitHub is still to be confirmed)
- [x] Cache size cap with oldest-first eviction (`MAX_CACHE_ENTRIES`)
- [x] Cache-hit concurrency test (1 to 100 users)
- [ ] Faster cache lookup under many users (move the lookup off the event loop, or add workers once state is shared)
- [ ] API versioning (`/v1/chat`)

## Notes on cost claims

This project runs entirely on free tiers (Groq free tier, local ChromaDB, local embeddings). Any "$ saved" / "₹ saved" figures are a **simulated** comparison against public GPT-4o pricing for illustrative purposes. Savings are calculated only on cache hits, not misses, to avoid overclaiming against a hypothetical baseline.
