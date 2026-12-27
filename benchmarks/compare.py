import numpy as np
def wilson(k, n, z=1.96):
    p = k/n; d = 1+z*z/n; c = p+z*z/(2*n); w = z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return 100*(c-w)/d, 100*(c+w)/d
def stats(d, t=.90):
    hit = (d["sim"] >= t) & ~d["R"].any(1); y = d["y"] == 1
    tp, fp = int((hit & y).sum()), int((hit & ~y).sum()); P, N = int(y.sum()), int((~y).sum())
    return tp, P, fp, N
for k in ("traps", "qqp"):
    print("==", k)
    for tag in ("before", "after"):
        d = np.load(f"scores_{tag}_{k}.npz"); tp, P, fp, N = stats(d)
        a, b = wilson(tp, P); c, e = wilson(fp, N)
        print(f"{tag:8s} true {100*tp/P:5.2f}% [{a:5.2f}-{b:5.2f}]  false {100*fp/N:5.2f}% [{c:5.2f}-{e:5.2f}]  wrong share of hits {100*fp/(tp+fp):.1f}%  (TP {tp}, FP {fp})")
    o, p = np.load(f"scores_before_{k}.npz"), np.load(f"scores_after_{k}.npz")
    ho, hp = (o["sim"] >= .9) & ~o["R"].any(1), (p["sim"] >= .9) & ~p["R"].any(1); y = o["y"] == 1
    print("pairs gained as true hits:", int((hp & ~ho & y).sum()), "| newly wrong hits:", int((hp & ~ho & ~y).sum()), "| wrong hits removed:", int((ho & ~hp & ~y).sum()), "| true hits lost:", int((ho & ~hp & y).sum()))
    # per guard, patched
    names = ["time", "numeric ID", "session", "country/state", "antonym", "negation prefix", "order/negation"]
    for tag in ("before", "after"):
        d = np.load(f"scores_{tag}_{k}.npz"); m = (d["sim"] >= .9); y = d["y"] == 1
        print(tag, "guard fires (true pairs lost / wrong pairs stopped, among sim>=0.90):",
              {n: f"{int((d['R'][:, i] & m & y).sum())}/{int((d['R'][:, i] & m & ~y).sum())}" for i, n in enumerate(names)})
    # no-guard threshold matching patched false rate
    d = np.load(f"scores_after_{k}.npz"); no = np.zeros(len(d["y"]), bool); y = d["y"] == 1
    tp, P, fp, N = stats(d)
    for t in np.arange(.90, .999, .001):
        h = d["sim"] >= t
        if (h & ~y).sum() <= fp: break
    print(f"no guards, same false-hit count: threshold {t:.3f} gives true {100*(h&y).sum()/P:.2f}%  (patched guards at 0.90: {100*tp/P:.2f}%)")
