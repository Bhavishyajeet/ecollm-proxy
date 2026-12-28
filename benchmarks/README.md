# Benchmarks

Offline evaluation of the semantic cache and router, as reported in Sections 8.5 to 8.7 of the project draft.
Everything here runs **without a model API key**: it scores the repository's own guard code on public and written data.

| Script | What it does |
|---|---|
| `make_traps.py`, `traps.csv` | 220 AI-written pairs: 120 paraphrases and 100 look-alike traps |
| `embed_qqp.py` | embeds every Quora Question Pairs question (about 30 minutes on one core, resumable) |
| `pairs_eval.py`, `check_evaluator.py` | scores each pair with the real guards; the check confirms it agrees with `check_cache()` |
| `analyze.py`, `compare.py` | threshold sweep, guard ablation, before/after table with confidence intervals |
| `workload.py`, `workload_ci.py`, `sweep_workload.py`, `intents.py` | three synthetic 300-query workloads |
| `scaling.py` | lookup time against cache size |
| `serve_for_bench.py`, `concurrency_bench.py` | cache-hit latency and throughput with 1 to 100 simultaneous users (start the first, then run the second; no API key needed) |
| `router_eval.py`, `router_eval_data.py`, `held_out.py` | routing accuracy on labelled prompts |

`out_before/` holds results for the code before the December fixes, `out_after/` after them.

## Setup

```bash
cd benchmarks
pip install matplotlib scikit-learn scipy onnxruntime tokenizers
export QQP=data/quora_duplicate_questions.tsv      # Quora Question Pairs file, tab separated
export MINILM_DIR=/path/to/all-MiniLM-L6-v2        # folder with model.onnx and tokenizer.json
python embed_qqp.py $QQP emb
TAG=after python pairs_eval.py $QQP emb      # use TAG=before for the older code
TAG=after python analyze.py && python compare.py
python check_evaluator.py                          # expect: disagreements: 0
```

To compare with the older code, check out the commit before the fixes into another folder and point
`GATEWAY_DIR` at its `gateway` folder with `TAG=before`.

## Limits

Trap pairs, workload questions and routing prompts are AI-written. Quora labels are noisy. Each pair is scored
against a single cached entry, and expiry is not exercised. Workload hit rates depend on assumed popularity and
are synthetic. The routing sets are small. Latency measurements are in `gateway/bench/`.
