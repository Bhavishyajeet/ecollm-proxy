import sys, csv, numpy as np, json
src = open("workload.py").read().split("SEEDS = range(10)")[0]; exec(src)
S = 30; res = {}
for idx, name in enumerate(CFG):
    R = [run(name, s, idx) for s in range(S)]
    h = np.array([x[0][-1] for x in R]); e = np.array([x[1][-1] for x in R]); w = np.array([x[2] for x in R]); hits = np.array([x[3] for x in R])
    ci = lambda v: 1.96*v.std(ddof=1)/np.sqrt(len(v))
    res[name] = dict(hit=h.mean(), hit_ci=ci(h), exact=e.mean(), wrong=w.sum(), hits=hits.sum())
    print(f"{name:17s} hit {h.mean():5.1f}% ±{ci(h):.1f} | exact-match {e.mean():5.1f}% ±{ci(e):.1f} | wrong hits {int(w.sum())} of {int(hits.sum())} over {S} streams")
