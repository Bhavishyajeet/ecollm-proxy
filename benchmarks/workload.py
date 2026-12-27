"""Graph 3: 300 sequential queries through the real check_cache/store_in_cache. Usage: python workload.py QQP.tsv"""
import sys, csv, random, functools, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import chromadb
import common; from common import C
from intents import FAQ, DOCS
C.embed_text = functools.lru_cache(maxsize=None)(C.embed_text)
csv.field_size_limit(10**7); client = chromadb.EphemeralClient()
rows = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"), delimiter="\t") if r.get("is_duplicate") in ("0", "1")]
def clusters():
    """Real-phrasing QQP intents: questions joined by 'duplicate' labels."""
    p = {}
    def f(x):
        while p.setdefault(x, x) != x: p[x] = p[p[x]]; x = p[x]
        return x
    for r in rows:
        a, b = f(r["question1"]), f(r["question2"])
        if r["is_duplicate"] == "1": p[a] = b
    g = {}
    for x in list(p): g.setdefault(f(x), []).append(x)
    return sorted(sorted(v) for v in g.values())
ALL = clusters(); MULTI = [c for c in ALL if 3 <= len(c) <= 8]; SINGLE = [c for c in ALL if len(c) == 1]
parse = lambda s: [line.split("|") for line in s.split("\n")]
#            name: (head intents,  Zipf exponent, share of one-off long-tail questions)
CFG = {"FAQ / course bot": (lambda r: parse(FAQ), 1.0, .20),
       "Developer docs": (lambda r: parse(DOCS), 0.7, .40),
       "General chat": (lambda r: r.sample(MULTI, 1000), 0.8, .70)}
def stream(name, seed, n=300):
    r = random.Random(seed); make, s, tail = CFG[name]; head = make(r)[:]; r.shuffle(head)
    w = [1/(i+1)**s for i in range(len(head))]; singles = iter(r.sample(SINGLE, n))
    for k in range(n):
        if r.random() < tail: yield f"t{k}", next(singles)[0]
        else:
            i = r.choices(range(len(head)), w)[0]; yield f"h{i}", r.choice(head[i])
def run(name, seed, idx):
    C._collection = client.create_collection(f"w{idx}_{seed}", metadata={"hnsw:space": "cosine"})
    seen, hits, wrong, exact, tokens, inr = set(), [], [], [], 0, 0.0
    for k, (intent, q) in enumerate(stream(name, seed)):
        ok, ans, _ = C.check_cache(q, session_id=f"user{k}")
        hits.append(ok); wrong.append(ok and ans != intent)
        key = " ".join(C._simple_tokens(q))
        exact.append(key in seen and not C._is_time_sensitive(q)); seen.add(key)
        if ok:   # same simulated-savings formula as main.py
            pt = round(len(q.split())*1.3); tokens += pt+150; inr += (pt/1000*.0025 + .15*.01)*83
        else: C.store_in_cache(q, intent, session_id=f"user{k}")
    client.delete_collection(C._collection.name)
    cum = lambda x: 100*np.cumsum(x)/np.arange(1, len(x)+1)
    return cum(hits), cum(exact), int(sum(wrong)), int(sum(hits)), tokens, inr
import os; OUTD = os.environ.get("OUTD", "out_after"); os.makedirs(OUTD, exist_ok=True)
SEEDS = range(30)
fig, ax = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True); out = []
for idx, (a, name) in enumerate(zip(ax, CFG)):
    R = [run(name, s, idx) for s in SEEDS]
    for col, lab, st in [(0, "semantic cache + guards", "-"), (1, "exact-match baseline", "--")]:
        M = np.array([x[col] for x in R]); x = np.arange(1, 301)
        a.plot(x, M.mean(0), st, label=lab); a.fill_between(x, M.min(0), M.max(0), alpha=.15)
    hit = np.mean([x[0][-1] for x in R]); ex = np.mean([x[1][-1] for x in R])
    wrong = np.mean([x[2] for x in R]); hits = np.mean([x[3] for x in R])
    tok_ = np.mean([x[4] for x in R]); inr = np.mean([x[5] for x in R])
    a.set_title(f"{name}\nhit {hit:.1f}% (exact {ex:.1f}%), wrong hits {wrong:.1f} of {hits:.0f}\nsimulated saving ₹{inr:.1f}, {tok_:,.0f} tokens", fontsize=9)
    a.set_xlabel("query number"); a.grid(alpha=.3)
    out.append([name, round(hit, 1), round(ex, 1), round(hits, 1), round(wrong, 1), round(100*wrong/hits, 1), round(tok_), round(inr, 2)])
ax[0].set_ylabel("cumulative hit rate (%)"); ax[0].legend(fontsize=8)
fig.suptitle("SYNTHETIC workloads: mean of 30 random streams, shaded min to max. Popularity and long-tail share are assumptions.", fontsize=10)
plt.tight_layout(); plt.savefig(OUTD + "/3_workload_hit_rate.png", dpi=170)
w = csv.writer(open(OUTD + "/3_workload_summary.csv", "w", newline=""))
w.writerow("workload hit_pct exact_match_pct hits wrong_hits wrong_pct_of_hits tokens_saved_sim inr_saved_sim".split()); w.writerows(out)
for r in out: print(r)
