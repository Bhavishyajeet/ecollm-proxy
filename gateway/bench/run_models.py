"""Cache hit vs standard vs heavy through your running gateway, then draws 4_latency.png.
  set API_KEY=your-gateway-key        (PowerShell: $env:API_KEY="...")
  python run_models.py
Start the gateway with an EMPTY cache. Resumable: run again after any stop."""
import os, csv, time, subprocess, sys, requests

URL = os.getenv("GATEWAY_URL", "http://127.0.0.1:8000") + "/chat"
KEY = os.environ["API_KEY"]
N, OUT = 50, "latency.csv"
GAP = {"standard": 8, "heavy": 25}        # heavy answers are long: stay under tokens-per-minute

S = ("recursion-free cooking|photosynthesis|ocean tides|the water cycle|a blue daytime sky|inflation|weather versus climate|how a refrigerator cools|"
     "pollination by bees|volcano formation|the greenhouse effect|how vaccines work|autumn leaf colours|comets versus asteroids|sound travel|"
     "earthquakes|supply and demand|solar panels|red blood cells|why ice floats|renewable energy|GPS positioning|black holes|the seasons|"
     "compilers|honey production|lightning|RAM versus storage|aircraft lift|biodiversity|fibre optic cables|mitochondria|opportunity cost|"
     "submarine buoyancy|rusting iron|HTTP versus HTTPS|composting|the ozone layer|magnetic compasses|cloud computing|antibiotics|"
     "twinkling stars|viruses versus bacteria|hydroelectric dams|machine learning|glacial valleys|human kidneys|DNS lookups|salt on icy roads|coral reefs|how soap cleans").split("|")[1:]
STANDARD = [f"Explain {t} in two short sentences." for t in S]
H = ("binary search|merge sort|quicksort|heap sort|Dijkstra's shortest paths|Bellman-Ford|Floyd-Warshall|topological sorting|breadth-first search|"
     "depth-first search|union-find|an LRU cache|a trie|the KMP matcher|Levenshtein distance|0/1 knapsack|longest increasing subsequence|"
     "Kadane's maximum subarray|quickselect|the sieve of Eratosthenes|Euclid's gcd|fast exponentiation|matrix multiplication|Gaussian elimination|"
     "Prim's spanning tree|Kruskal's spanning tree|Huffman coding|A-star search|reservoir sampling|the Fisher-Yates shuffle|a Bloom filter|"
     "consistent hashing|a skip list|red-black tree insertion|AVL rotations|a segment tree|a Fenwick tree|activity selection|coin change|"
     "the N-queens solver|sudoku backtracking|Tarjan's components|cycle detection|the two-sum lookup|sliding window maximum|"
     "merge of k sorted lists|binary tree serialization|convex hull construction|the fast Fourier transform|Rabin-Karp").split("|")
HEAVY = [f"Explain the algorithm for {t} and state its complexity." for t in H]
assert len(STANDARD) == N and len(HEAVY) == N

done = {(r["path"], int(r["i"])) for r in csv.DictReader(open(OUT))} if os.path.exists(OUT) else set()
new = not os.path.exists(OUT)
f = open(OUT, "a", newline=""); w = csv.writer(f)
if new: w.writerow(["path", "i", "seconds", "completion_tokens"])

def call(prompt):
    t = time.perf_counter()
    r = requests.post(URL, headers={"X-API-Key": KEY}, json={"prompt": prompt, "session_id": "bench"}, timeout=300)
    sec = time.perf_counter() - t
    if r.status_code != 200: sys.exit(f"stopped: HTTP {r.status_code} {r.text[:200]}\nWait, then run again; it resumes.")
    return r.json(), sec

def save(path, i, sec, tok):
    w.writerow([path, i, round(sec, 4), tok]); f.flush(); print(path, i + 1, "/", N, round(sec, 3), "s")

for path, prompts in [("standard", STANDARD), ("heavy", HEAVY)]:
    for i, p in enumerate(prompts):
        if (path, i) in done: continue
        d, sec = call(p)
        if d["source"] == f"groq_{path}": save(path, i, sec, d["completion_tokens"])
        else: print("skipped, came from", d["source"], "->", p)
        time.sleep(GAP[path])
for i, p in enumerate(STANDARD):          # same prompts again = cache hits, same machine
    if ("cache", i) in done: continue
    d, sec = call(p)
    if d["source"] == "cache": save("cache", i, sec, "")
    else: print("skipped, not a cache hit:", p); time.sleep(GAP["standard"])
f.close()
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "plot_latency.py"), OUT, "4_latency.png"])