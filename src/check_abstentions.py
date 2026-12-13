import ast
import json
from datasets import load_dataset

answers = json.load(open("results/answers_dev.json"))
queries = load_dataset("freshstack/queries-oct-2024", "langchain")["test"]

relevant = {}
for q in queries:
    if q["query_id"] not in answers:
        continue
    nuggets = q["nuggets"]
    if isinstance(nuggets, str):
        nuggets = ast.literal_eval(nuggets)
    ids = set()
    for n in nuggets:
        ids.update(n.get("relevant_corpus_ids", []))
    relevant[q["query_id"]] = ids

groups = {"answered": [], "refused": []}
for qid, r in answers.items():
    has_correct_page = len(set(r["retrieved_ids"]) & relevant[qid]) > 0
    groups["refused" if r["abstained"] else "answered"].append(has_correct_page)

for name, flags in groups.items():
    print(f"{name}: {len(flags)} questions, "
          f"{sum(flags)} had a correct page among the 6 retrieved, "
          f"{len(flags) - sum(flags)} did not")