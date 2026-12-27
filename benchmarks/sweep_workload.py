"""Same streams at several thresholds (guards on). Usage: python sweep_workload.py QQP.tsv"""
import sys, csv, numpy as np
src = open("workload.py").read().split("SEEDS = range(10)")[0]; exec(src)
w = csv.writer(open("out_after/3b_workload_by_threshold.csv", "w", newline="")); w.writerow(["workload", "threshold", "hit_pct", "wrong_pct_of_hits"])
for idx, name in enumerate(CFG):
    for t in [.80, .85, .90, .95]:
        C.SIMILARITY_THRESHOLD = t
        R = [run(name, s, f"{idx}-{int(t*100)}") for s in range(10)]
        h = np.mean([x[0][-1] for x in R]); wr = 100*sum(x[2] for x in R)/max(sum(x[3] for x in R), 1)
        w.writerow([name, t, round(h, 1), round(wr, 1)]); print(name, t, round(h, 1), round(wr, 1))
