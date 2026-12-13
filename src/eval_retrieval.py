import sys
import ast
import json
from pathlib import Path
from datasets import load_dataset
import retrieval

METHODS = {
    "bm25 (keywords)": retrieval.search_bm25,
    "dense (meaning)": retrieval.search_dense,
    "hybrid (both)": retrieval.search_hybrid,
}

splits = json.load(open("data/splits.json"))
SPLIT = sys.argv[1] if len(sys.argv) > 1 else "dev"
dev_ids = set(splits[SPLIT])
queries = load_dataset("freshstack/queries-oct-2024", "langchain")["test"]
dev_queries = [q for q in queries if q["query_id"] in dev_ids]


def relevant_ids(q):
    nuggets = q["nuggets"]
    if isinstance(nuggets, str):
        nuggets = ast.literal_eval(nuggets)
    ids = set()
    for n in nuggets:
        ids.update(n.get("relevant_corpus_ids", []))
    return ids


def evaluate(search_fn):
    hit10 = recall10 = recall50 = 0.0
    n = 0
    per_query = []
    for q in dev_queries:
        relevant = relevant_ids(q)
        if not relevant:
            continue
        question = q["query_title"] + "\n" + q["query_text"]
        retrieved = [c["id"] for c in search_fn(question, k=50)]
        top10, top50 = set(retrieved[:10]), set(retrieved)
        f10, f50 = len(relevant & top10), len(relevant & top50)
        hit10 += 1 if f10 > 0 else 0
        recall10 += f10 / len(relevant)
        recall50 += f50 / len(relevant)
        n += 1
        per_query.append({"query_id": q["query_id"], "n_relevant": len(relevant),
                          "found_top10": f10, "found_top50": f50})
    return {"hit10": hit10 / n, "recall10": recall10 / n,
            "recall50": recall50 / n, "per_query": per_query}


results = {}
for name, fn in METHODS.items():
    print(f"Scoring {name}...")
    results[name] = evaluate(fn)

print(f"\n{'Method':<18}{'Hit@10':>8}{'Recall@10':>11}{'Recall@50':>11}")
for name, r in results.items():
    print(f"{name:<18}{r['hit10']:>8.2f}{r['recall10']:>11.2f}{r['recall50']:>11.2f}")

Path("results").mkdir(exist_ok=True)
with open(f"results/retrieval_{SPLIT}_comparison.json", "w") as f:
    json.dump(results, f, indent=2)
print("\nSaved to results/retrieval_dev_comparison.json")