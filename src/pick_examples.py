import ast
import json
from pathlib import Path
from datasets import load_dataset

SPLIT = "test"
answers = json.load(open(f"results/answers_{SPLIT}.json"))
nug = json.load(open(f"results/nugget_scores_{SPLIT}.json"))
cites = json.load(open(f"results/citation_scores_{SPLIT}.json"))
queries = load_dataset("freshstack/queries-oct-2024", "langchain")["test"]
queries = {q["query_id"]: q for q in queries if q["query_id"] in answers}


def relevant(q):
    n = q["nuggets"]
    if isinstance(n, str):
        n = ast.literal_eval(n)
    ids = set()
    for x in n:
        ids.update(x.get("relevant_corpus_ids", []))
    return ids


def has_correct_page(qid):
    return bool(set(answers[qid]["retrieved_ids"]) & relevant(queries[qid]))


out = []


def show(title, qid):
    q, r = queries[qid], answers[qid]
    out.append(f"## {title}\n")
    out.append(f"**Question {qid}:** {q['query_title']}\n")
    out.append(f"Key-fact coverage: {nug[qid]['coverage']:.2f} | "
               f"correct page among the 6 retrieved: "
               f"{'yes' if has_correct_page(qid) else 'no'}\n")
    out.append("**Answer:**\n\n" + r["answer"][:1800] + "\n\n---\n")


answered = sorted((q for q in answers if not answers[q]["abstained"]),
                  key=lambda q: (nug[q]["coverage"], q))
for qid in answered[::-1][:3]:
    show("GOOD ANSWER (highest key-fact coverage)", qid)
for qid in answered[:3]:
    show("POOR ANSWER (lowest key-fact coverage)", qid)

cautious = [q for q in answers if answers[q]["abstained"] and has_correct_page(q)]
for qid in cautious[:3]:
    show("POSSIBLY OVER-CAUTIOUS REFUSAL (a correct page was available)", qid)
out.append(f"(Refusals that had a correct page available: {len(cautious)} of "
           f"{sum(answers[q]['abstained'] for q in answers)})\n")

out.append("## UNSUPPORTED CITATIONS\n")
count = 0
for qid, items in cites.items():
    for x in items:
        if x["verdict"] == "unsupported" and count < 6:
            out.append(f"- Question {qid}: claim \"{x['claim']}\" cited as `{x['cited_id']}`")
            count += 1

out.append("\n## INVENTED OR MISSING CITATION IDS\n")
for qid, r in answers.items():
    bad = [c for c in r["cited_ids"] if c not in r["retrieved_ids"]]
    if bad:
        out.append(f"- Question {qid}: cited {bad}")

Path("results/examples_test.md").write_text("\n".join(out), encoding="utf-8")
print("Wrote results/examples_test.md")