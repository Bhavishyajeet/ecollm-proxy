"""Graphs 1 and 2 plus their tables. Usage: python analyze.py"""
import os, csv, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
TAG = os.environ.get("TAG", "after"); OUT = "out_" + TAG; os.makedirs(OUT, exist_ok=True)
NAMES = ["time-sensitive", "numeric ID", "session", "country/state", "antonym", "negation prefix", "order/negation"]
sets = {k: np.load(f"scores_{TAG}_{k}.npz") for k in ["qqp", "traps", "paws"] if os.path.exists(f"scores_{TAG}_{k}.npz")}
TITLE = {"qqp": "Quora Question Pairs", "traps": "AI-written trap pairs", "paws": "PAWS"}
def rates(d, t, rej):
    hit = (d["sim"] >= t) & ~rej; y = d["y"] == 1
    tp, fp = (hit & y).sum(), (hit & ~y).sum()
    return 100*tp/y.sum(), 100*fp/(~y).sum(), int(tp), int(fp)
ts = np.round(np.arange(.70, .981, .01), 2)
fig, ax = plt.subplots(1, len(sets), figsize=(6.2*len(sets), 4.6), sharey=True); table = []
for a, (k, d) in zip(np.atleast_1d(ax), sets.items()):
    for label, rej, ls in [("similarity only", np.zeros(len(d["y"]), bool), "--"), ("with guards", d["R"].any(1), "-")]:
        r = [rates(d, t, rej) for t in ts]
        a.plot(ts, [x[0] for x in r], "g"+ls, label=f"true hits, {label}")
        a.plot(ts, [x[1] for x in r], "r"+ls, label=f"false hits, {label}")
        for t, x in zip(ts, r):
            table.append([k, label, t, round(x[0], 2), round(x[1], 2), x[2], x[3], round(100*x[3]/max(x[2]+x[3], 1), 1)])
    a.axvline(.90, color="k", lw=.8, ls=":"); n = len(d["y"]); p = int(d["y"].sum())
    a.set_title(f"{TITLE[k]} ({n:,} pairs: {p:,} same, {n-p:,} different)", fontsize=10)
    a.set_xlabel("similarity threshold"); a.grid(alpha=.3)
np.atleast_1d(ax)[0].set_ylabel("% of that class served from cache"); np.atleast_1d(ax)[0].legend(fontsize=8)
plt.tight_layout(); plt.savefig(OUT + "/1_threshold_sweep.png", dpi=170); plt.close()
w = csv.writer(open(OUT + "/1_threshold_sweep.csv", "w", newline=""))
w.writerow("set mode threshold true_hit_pct false_hit_pct true_hits false_hits wrong_pct_of_hits".split()); w.writerows(table)

fig, ax = plt.subplots(2, len(sets), figsize=(6.2*len(sets), 7), sharex=True, squeeze=False); ab = []
steps = ["similarity only"] + ["+ " + n for n in NAMES]
for j, (k, d) in enumerate(sets.items()):
    res = [rates(d, .90, d["R"][:, :i].any(1)) for i in range(len(NAMES)+1)]
    for row, idx, col, lab in [(0, 1, "tab:red", "false hits (%)"), (1, 0, "tab:green", "true hits (%)")]:
        a = ax[row][j]; b = a.bar(range(len(res)), [r[idx] for r in res], color=col)
        a.bar_label(b, fmt="%.1f", fontsize=8); a.set_ylabel(lab); a.margins(y=.15)
    ax[0][j].set_title(TITLE[k] + " at threshold 0.90", fontsize=10)
    ax[1][j].set_xticks(range(len(steps)), steps, rotation=40, ha="right", fontsize=8)
    for s, r in zip(steps, res): ab.append([k, s, round(r[0], 2), round(r[1], 2), r[2], r[3]])
plt.tight_layout(); plt.savefig(OUT + "/2_guard_ablation.png", dpi=170); plt.close()
w = csv.writer(open(OUT + "/2_guard_ablation.csv", "w", newline=""))
w.writerow("set step true_hit_pct false_hit_pct true_hits false_hits".split()); w.writerows(ab)
for r in ab: print(*r)
for r in table:
    if r[2] in (.80,.85,.90,.92,.95,.98): print(*r)
print("-- leave one guard out / candidate fixes, at 0.90: true%, false%, TP, FP")
for k, d in sets.items():
    full = d["R"].any(1); print(k, "current", rates(d, .9, full))
    for i, n in enumerate(NAMES):
        print(k, "without", n, rates(d, .9, np.delete(d["R"], i, 1).any(1)))
    R = d["R"].copy(); R[:, 3], R[:, 4], R[:, 5] = d["V"][:, 0], d["V"][:, 1], d["V"][:, 2]
    for name, cols in [("fix country", [3]), ("fix antonym", [4]), ("5 prefixes", [5]), ("all three", [3,4,5])]:
        Q = d["R"].copy(); Q[:, cols] = R[:, cols]; print(k, name, rates(d, .9, Q.any(1)))

print("-- same false-hit rate: guards@0.90 vs raising the threshold with no guards")
for k, d in sets.items():
    g = rates(d, .90, d["R"].any(1)); no = np.zeros(len(d["y"]), bool)
    for t in np.arange(.90, .999, .001):
        r = rates(d, t, no)
        if r[1] <= g[1]: break
    print(k, "guards: true %.2f false %.2f | no guards t=%.3f: true %.2f false %.2f" % (g[0], g[1], t, r[0], r[1]))
