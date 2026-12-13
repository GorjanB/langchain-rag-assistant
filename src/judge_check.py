import ast
import json
import random
from pathlib import Path
from datasets import load_dataset

answers = json.load(open("results/answers_dev.json"))
scores = json.load(open("results/nugget_scores_dev.json"))
queries = load_dataset("freshstack/queries-oct-2024", "langchain")["test"]
queries = {q["query_id"]: q for q in queries if q["query_id"] in answers}


def get_nuggets(q):
    n = q["nuggets"]
    if isinstance(n, str):
        n = ast.literal_eval(n)
    return [x["text"] for x in n]


answered = [qid for qid, s in scores.items() if not s["abstained"]]
random.Random(1).shuffle(answered)

lines = []
for qid in answered[:8]:
    q = queries[qid]
    lines.append(f"## Question {qid}: {q['query_title']}\n")
    lines.append("### Answer\n")
    lines.append(answers[qid]["answer"] + "\n")
    lines.append("### Key facts and the grader's verdict\n")
    for i, (fact, verdict) in enumerate(zip(get_nuggets(q), scores[qid]["verdicts"]), start=1):
        lines.append(f"{i}. **[{verdict.upper()}]** {fact}")
    lines.append("\n---\n")

Path("results/judge_check.md").write_text("\n".join(lines), encoding="utf-8")
print("Wrote results/judge_check.md")