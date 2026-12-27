"""Sanity: the pair scorer must agree with the real check_cache() on every trap pair."""
import csv, numpy as np
from common import C, embed, rejects
bad = 0
for r in csv.DictReader(open("traps.csv")):
    a, b = r["prompt_a"], r["prompt_b"]
    ids = C._collection.get()["ids"]
    if ids: C._collection.delete(ids=ids)
    C.store_in_cache(a, "x", session_id="s1")
    real = C.check_cache(b, session_id="s2")[0]
    mine = float(np.dot(embed(a), embed(b))) >= 0.90 and not any(rejects(a, b))
    bad += real != mine
print("disagreements:", bad)
