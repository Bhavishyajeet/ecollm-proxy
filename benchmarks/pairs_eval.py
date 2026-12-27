"""Scores every QQP pair and trap pair with the real guards. Usage: python pairs_eval.py QQP.tsv EMB_DIR [--paws dev_and_test.tsv]"""
import sys, os, csv, glob, re, numpy as np
from common import C, embed, rejects, GUARDS
csv.field_size_limit(10**7)
def variants(a, b):
    """Candidate fixes, measured but NOT applied to the repo."""
    def terms(t, cat):  # whole word for short names
        t = t.lower()
        return {x for x in cat if (re.search(rf"\b{x}\b", t) if x in C._SHORT_TERMS else x in t)}
    cat = any(terms(a, k) != terms(b, k) for k in C._CONFUSABLE_CATEGORIES)
    wa, wb = set(C._simple_tokens(a)), set(C._simple_tokens(b))
    ant = any((x in wa and y in wb and y not in wa and x not in wb) or (y in wa and x in wb and x not in wa and y not in wb)
              for x, y in C._ANTONYM_PAIRS)
    pat = re.compile(r"\b(il|im|in|un|non)([a-z]{3,})\b")
    na, nb = {m[1] for m in pat.findall(a.lower())}, {m[1] for m in pat.findall(b.lower())}
    neg = any(x in b.lower() and x not in nb for x in na) or any(x in a.lower() and x not in na for x in nb)
    return [cat, ant, neg]
def run(name, pairs, sims):
    n = len(pairs); R = np.zeros((n, len(GUARDS)), bool); V = np.zeros((n, 3), bool)
    for i in np.where(sims >= 0.70)[0]:
        a, b = pairs[i][:2]; R[i] = rejects(a, b)
    np.savez_compressed(f"scores_{os.environ.get('TAG','after')}_{name}.npz", sim=sims, y=np.array([p[2] for p in pairs]), R=R, V=V)
    print(name, n, "pairs done")
if __name__ == "__main__":
    t = list(csv.DictReader(open("traps.csv")))
    tp = [(r["prompt_a"], r["prompt_b"], int(r["label"])) for r in t]
    sim = lambda ps: np.array([np.dot(embed(a), embed(b)) for a, b, _ in ps])
    run("traps", tp, sim(tp))
    rows = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"), delimiter="\t")
            if r.get("question1") and r.get("question2") and r.get("is_duplicate") in ("0", "1")]
    qs = sorted({q for r in rows for q in (r["question1"], r["question2"])}, key=lambda s: (len(s), s))
    E = np.concatenate([np.load(f) for f in sorted(glob.glob(sys.argv[2] + "/*.npy"))]); assert len(E) == len(qs)
    ix = {q: i for i, q in enumerate(qs)}
    qp = [(r["question1"], r["question2"], int(r["is_duplicate"])) for r in rows]
    run("qqp", qp, np.einsum("ij,ij->i", E[[ix[p[0]] for p in qp]], E[[ix[p[1]] for p in qp]]))
    if "--paws" in sys.argv:
        pp = [(r["sentence1"], r["sentence2"], int(r["label"])) for r in
              csv.DictReader(open(sys.argv[sys.argv.index("--paws") + 1], encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)]
        run("paws", pp, sim(pp))
