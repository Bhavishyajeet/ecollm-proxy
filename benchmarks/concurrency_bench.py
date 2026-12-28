"""Cache-hit latency and throughput with many simultaneous users (no model calls, no API key).
Start serve_for_bench.py first, then:  python concurrency_bench.py [URL]"""
import asyncio, json, sys, time
import httpx, numpy as np
URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8011") + "/chat"
HEAD = {"X-API-Key": "benchkey"}
PROMPTS = json.load(open("bench_prompts.json"))
TOTAL = 600
async def user(client, queue, lat, bad):
    while True:
        try: i = queue.get_nowait()
        except asyncio.QueueEmpty: return
        t = time.perf_counter()
        r = await client.post(URL, headers=HEAD, json={"prompt": PROMPTS[i % len(PROMPTS)], "session_id": "bench"})
        lat.append(time.perf_counter() - t)
        if r.status_code != 200 or r.json().get("source") != "cache": bad.append(r.status_code)
async def level(c):
    queue = asyncio.Queue(); [queue.put_nowait(i) for i in range(TOTAL)]; lat, bad = [], []
    async with httpx.AsyncClient(timeout=60, limits=httpx.Limits(max_connections=c)) as client:
        t = time.perf_counter(); await asyncio.gather(*[user(client, queue, lat, bad) for _ in range(c)]); wall = time.perf_counter() - t
    v = np.array(lat) * 1000
    return c, np.percentile(v, 50), np.percentile(v, 95), np.percentile(v, 99), TOTAL / wall, len(bad)
async def main():
    async with httpx.AsyncClient(timeout=60) as client:        # warm-up
        for p in PROMPTS[:20]: await client.post(URL, headers=HEAD, json={"prompt": p, "session_id": "bench"})
    print(f"{'users':>6} {'p50 ms':>8} {'p95 ms':>8} {'p99 ms':>8} {'req/s':>8} {'errors':>7}")
    for c in (1, 10, 50, 100):
        r = await level(c); print(f"{r[0]:6d} {r[1]:8.1f} {r[2]:8.1f} {r[3]:8.1f} {r[4]:8.1f} {r[5]:7d}")
asyncio.run(main())
