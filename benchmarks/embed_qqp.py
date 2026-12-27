"""Embed every unique QQP question (resumable). Usage: python embed_qqp.py QQP.tsv OUTDIR [seconds]"""
import sys, os, csv, time, numpy as np
from local_embed import tok, sess, names
csv.field_size_limit(10**7)
src, out = sys.argv[1], sys.argv[2]; budget = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9
os.makedirs(out, exist_ok=True)
rows = [r for r in csv.DictReader(open(src, encoding="utf-8"), delimiter="\t")
        if r.get("question1") and r.get("question2") and r.get("is_duplicate") in ("0", "1")]
qs = sorted({q for r in rows for q in (r["question1"], r["question2"])}, key=lambda s: (len(s), s))
def batch(texts):
    enc = tok.encode_batch(texts); L = max(len(e.ids) for e in enc)
    pad = lambda x: x + [0] * (L - len(x))
    f = {"input_ids": np.array([pad(e.ids) for e in enc]), "attention_mask": np.array([pad(e.attention_mask) for e in enc]),
         "token_type_ids": np.array([pad(e.type_ids) for e in enc])}
    h = sess.run(None, {k: v.astype(np.int64) for k, v in f.items() if k in names})[0]
    m = f["attention_mask"][:, :, None]
    v = (h * m).sum(1) / m.sum(1)
    return (v / np.linalg.norm(v, axis=1, keepdims=True)).astype(np.float32)
t = time.time(); CH = 8192
for i in range(0, len(qs), CH):
    p = f"{out}/{i:07d}.npy"
    if os.path.exists(p): continue
    if time.time() - t > budget: print("partial", i, len(qs)); sys.exit()
    np.save(p, np.concatenate([batch(qs[j:j+64]) for j in range(i, min(i+CH, len(qs)), 64)]))
print("done", len(rows), "pairs", len(qs), "questions")
