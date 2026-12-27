import os
import sys, csv, glob, time, numpy as np
GW = __import__("os").environ.get("GATEWAY_DIR")
from common import C, embed
import local_embed
csv.field_size_limit(10**7)
rows = list(csv.DictReader(open(os.environ.get("QQP", "data/quora_duplicate_questions.tsv"), encoding="utf-8"), delimiter="\t"))
qs = sorted({q for r in rows for q in (r["question1"], r["question2"])}, key=lambda s: (len(s), s))
E = np.concatenate([np.load(f) for f in sorted(glob.glob("emb/*.npy"))])
rng = np.random.default_rng(0); order = rng.permutation(len(qs)); store, probe = order[:100000], order[-200:]
col = C._collection; added = 0; t0 = time.time()
def pct(v): return f"p50 {np.percentile(v,50)*1000:6.2f} ms  p95 {np.percentile(v,95)*1000:6.2f} ms"
print("component timings on this machine (1 CPU core); 200 probe questions that are not in the cache")
for size in [100, 1000, 10000, 30000, 60000, 100000]:
    while added < size:
        ix = store[added:min(added+2000, size)]
        col.add(ids=[str(i) for i in ix], embeddings=E[ix].tolist(), metadatas=[{"prompt": qs[i], "answer": "x", "created_at": time.time(), "session_id": ""} for i in ix])
        added += len(ix)
    if time.time() - t0 > 215: print("stopping before", size); break
    emb, qry, tot = [], [], []
    for i in probe:
        t = time.perf_counter(); v = embed(qs[i]); t1 = time.perf_counter()
        col.query(query_embeddings=[v], n_results=5); t2 = time.perf_counter()
        emb.append(t1-t); qry.append(t2-t1)
        t = time.perf_counter(); C.check_cache(qs[i], session_id="u"); tot.append(time.perf_counter()-t)
    print(f"{size:7d} entries | embed {pct(emb)} | vector search {pct(qry)} | whole check_cache {pct(tot)}")
