import numpy as np, collections
from common import C, embed, rejects, GUARDS
from intents import FAQ, DOCS
for name, s in [("FAQ", FAQ), ("DOCS", DOCS)]:
    ex = collections.Counter(); pa = []
    for line in s.split("\n"):
        q = line.split("|")
        for a in q:
            for g, r in zip(GUARDS, rejects(a, a)):
                if r: ex[g] += 1
            if any(rejects(a, a)): print("  never repeats-hits:", a)
        pa += [float(np.dot(embed(a), embed(b))) >= .9 for i, a in enumerate(q) for b in q[i+1:]]
    print(name, "identical question rejected by:", dict(ex), "| paraphrase pairs >=0.90: %d of %d" % (sum(pa), len(pa)))
