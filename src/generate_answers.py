import json
from pathlib import Path
from datasets import load_dataset
from ask import ask

import sys
SPLIT = sys.argv[1] if len(sys.argv) > 1 else "dev"
OUT = Path(f"results/answers_{SPLIT}.json")
Path("results").mkdir(exist_ok=True)

splits = json.load(open("data/splits.json"))
wanted = set(splits[SPLIT])
queries = load_dataset("freshstack/queries-oct-2024", "langchain")["test"]
queries = [q for q in queries if q["query_id"] in wanted]

done = json.load(open(OUT)) if OUT.exists() else {}

for n, q in enumerate(queries, start=1):
    if q["query_id"] in done:
        continue
    print(f"[{n}/{len(queries)}] {q['query_title'][:70]}")
    result = ask(q["query_title"] + "\n" + q["query_text"])
    result["query_id"] = q["query_id"]
    done[q["query_id"]] = result
    with open(OUT, "w") as f:
        json.dump(done, f, indent=2)

rs = list(done.values())
abstained = sum(r["abstained"] for r in rs)
print(f"\nQuestions answered: {len(rs)}")
print(f"Said 'not enough information': {abstained}")
print(f"Average seconds per question: "
      f"{sum(r['retrieval_seconds'] + r['generation_seconds'] for r in rs) / len(rs):.1f}")
print(f"Total tokens: {sum(r['input_tokens'] for r in rs):,} in, "
      f"{sum(r['output_tokens'] for r in rs):,} out")
print(f"\nSaved to {OUT}")