import ast
import json
from pathlib import Path
from dotenv import load_dotenv
import anthropic
from datasets import load_dataset

load_dotenv()
client = anthropic.Anthropic()
JUDGE_MODEL = "claude-sonnet-5-5"
import sys
SPLIT = sys.argv[1] if len(sys.argv) > 1 else "dev"
ANSWERS = Path(f"results/answers_{SPLIT}.json")
OUT = Path(f"results/nugget_scores_{SPLIT}.json")

JUDGE_SYSTEM = """You are a strict grader of technical answers.
You get a question, an answer, and a numbered list of key facts.
For each key fact, decide whether the ANSWER states it:
- "yes": clearly stated
- "partial": touched on but incomplete or vague
- "no": absent or contradicted
Judge only what the answer says, not whether the fact is true in general.
Reply with ONLY a JSON list, one object per key fact, like:
[{"nugget": 1, "verdict": "yes"}, {"nugget": 2, "verdict": "no"}]"""

answers = json.load(open(ANSWERS))
queries = load_dataset("freshstack/queries-oct-2024", "langchain")["test"]
queries = {q["query_id"]: q for q in queries if q["query_id"] in answers}


def get_nuggets(q):
    n = q["nuggets"]
    if isinstance(n, str):
        n = ast.literal_eval(n)
    return [x["text"] for x in n]


def judge(question, answer, nuggets):
    facts = "\n".join(f"{i}. {t}" for i, t in enumerate(nuggets, start=1))
    prompt = (f"Question:\n{question[:3000]}\n\nAnswer to grade:\n{answer}\n\n"
              f"Key facts:\n{facts}")
    reply = client.messages.create(
        model=JUDGE_MODEL, max_tokens=3000, system=JUDGE_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in reply.content if b.type == "text")
    data = json.loads(text[text.index("["): text.rindex("]") + 1])
    data = sorted(data, key=lambda d: d["nugget"])
    return [d["verdict"] for d in data]


def coverage(verdicts):
    points = {"yes": 1.0, "partial": 0.5, "no": 0.0}
    return sum(points[v] for v in verdicts) / len(verdicts)


Path("results").mkdir(exist_ok=True)
scores = json.load(open(OUT)) if OUT.exists() else {}

for n, (qid, r) in enumerate(answers.items(), start=1):
    if qid in scores:
        continue
    nuggets = get_nuggets(queries[qid])
    if not nuggets:
        continue
    if r["abstained"]:
        verdicts = ["no"] * len(nuggets)
    else:
        print(f"[{n}/{len(answers)}] grading {qid}")
        try:
            verdicts = judge(r["question"], r["answer"], nuggets)
            assert len(verdicts) == len(nuggets)
        except Exception as e:
            print("   unexpected grader output, skipping (rerun to retry):", e)
            continue
    scores[qid] = {"abstained": r["abstained"], "verdicts": verdicts,
                   "coverage": coverage(verdicts)}
    with open(OUT, "w") as f:
        json.dump(scores, f, indent=2)

allq = list(scores.values())
ans = [s for s in allq if not s["abstained"]]
print(f"\nQuestions graded: {len(allq)}")
print(f"Average key-fact coverage, all questions (refusals count as 0): "
      f"{sum(s['coverage'] for s in allq) / len(allq):.2f}")
print(f"Average key-fact coverage, answered questions only: "
      f"{sum(s['coverage'] for s in ans) / len(ans):.2f}")
print(f"\nSaved to {OUT}")