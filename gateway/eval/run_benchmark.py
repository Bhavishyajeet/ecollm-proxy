import csv
import requests
import time

API_URL = "http://127.0.0.1:8000/chat"

def run_benchmark(input_path, output_path):
    with open(input_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        response = requests.post(API_URL, json={"prompt": row["prompt"]}, timeout=30)
        data = response.json()

        source = data.get("source", "error")
        row["similarity"] = data.get("similarity") or data.get("best_similarity")
        row["actual_cache_behavior"] = "hit" if source == "cache" else "miss"
        row["actual_route"] = (
            "heavy" if source == "groq_heavy"
            else "standard" if source == "groq_standard"
            else "cache"
        )

        print(f"'{row['prompt'][:50]}...' -> {source}")
        time.sleep(0.5)  # be polite to the free-tier rate limit

    fieldnames = list(rows[0].keys())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nDone. Results saved to {output_path}")

if __name__ == "__main__":
    run_benchmark("eval/eval_dataset.csv", "eval/results_run3_final.csv")