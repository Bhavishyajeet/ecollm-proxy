"""Graph 4 from latency.csv. Paths without data are labelled, never filled in."""
import csv, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
src = sys.argv[1] if len(sys.argv) > 1 else "latency.csv"; dst = sys.argv[2] if len(sys.argv) > 2 else "4_latency.png"
rows = list(csv.DictReader(open(src)))
fig, ax = plt.subplots(1, 3, figsize=(11, 4.2))
for a, (p, lab) in zip(ax, [("cache", "Cache hit (ms)"), ("standard", "Standard 20b (s)"), ("heavy", "Heavy 120b (s)")]):
    v = np.array([float(r["seconds"]) for r in rows if r["path"] == p]) * (1000 if p == "cache" else 1)
    a.set_title(lab, fontsize=10)
    if not len(v): a.text(.5, .5, "NOT MEASURED YET", ha="center", transform=a.transAxes); a.set_xticks([]); a.set_yticks([]); continue
    a.boxplot(v); a.set_ylim(0, v.max()*1.15); a.set_xticks([1], [f"N={len(v)}\np50 {np.percentile(v,50):.3g}\np95 {np.percentile(v,95):.3g}"])
    print(p, len(v), "p50", np.percentile(v, 50), "p95", np.percentile(v, 95))
fig.suptitle("Latency (each panel has its own scale)", fontsize=10); plt.tight_layout(); plt.savefig(dst, dpi=170)