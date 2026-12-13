import json
import re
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
OUT = Path(f"results/citation_scores_{SPLIT}.json")

JUDGE_SYSTEM = """You check whether citations in an answer are supported by the cited documentation excerpts.
You get an answer and the full text of each excerpt it cites.
Find every factual claim in the answer that has a citation in square brackets.
For each claim and each excerpt cited for it, decide:
- "supported": the excerpt clearly states or directly implies the claim
- "partial": the excerpt covers only part of the claim, or the claim goes beyond it
- "unsupported": the excerpt does not back the claim
Ignore sentences with no citation. A claim citing two excerpts gets two entries.
Reply with ONLY a JSON list like:
[{"claim": "short paraphrase", "cited_id": "the id", "verdict": "supported"}]"""

answers = json.load(open(ANSWERS))
answered = {q: r for q, r in answers.items() if not r["abstained"]}

# --- Check 1 (free): are the cited IDs real? ---
total_cited = valid_cited = no_citations = 0
for r in answered.values():
    if not r["cited_ids"]:
        no_citations += 1
    for c in r["cited_ids"]:
        total_cited += 1
        valid_cited += c in r["retrieved_ids"]

print(f"Answered questions: {len(answered)}")
print(f"Answers with no citation at all: {no_citations}")
print(f"Citations that point to a page the chatbot really received: "
      f"{valid_cited} of {total_cited}")

# --- Check 2 (Claude as grader): does the page support the claim? ---
corpus = load_dataset("freshstack/corpus-oct-2024", "langchain")["train"]
text_of = dict(zip(corpus["_id"], corpus["text"]))


def judge(answer, cited_ids):
    excerpts = "\n\n".join(f"[{c}]\n{text_of[c][:6000]}" for c in cited_ids)
    prompt = f"Answer:\n{answer}\n\nCited excerpts:\n\n{excerpts}"
    reply = client.messages.create(
        model=JUDGE_MODEL, max_tokens=3000, system=JUDGE_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in reply.content if b.type == "text")
    start = re.search(r"\[\s*\{", text).start()
    data, _ = json.JSONDecoder().raw_decode(text[start:])
    return data


Path("results").mkdir(exist_ok=True)
done = json.load(open(OUT)) if OUT.exists() else {}

for n, (qid, r) in enumerate(answered.items(), start=1):
    if qid in done:
        continue
    real_ids = [c for c in r["cited_ids"] if c in text_of and c in r["retrieved_ids"]]
    if not real_ids:
        done[qid] = []
        continue
    print(f"[{n}/{len(answered)}] checking citations for {qid}")
    try:
        done[qid] = judge(r["answer"], real_ids)
    except Exception as e:
        print("   unexpected grader output, skipping (rerun to retry):", e)
        continue
    with open(OUT, "w") as f:
        json.dump(done, f, indent=2)

with open(OUT, "w") as f:
    json.dump(done, f, indent=2)

items = [x for v in done.values() for x in v]
counts = {k: sum(1 for x in items if x["verdict"] == k)
          for k in ("supported", "partial", "unsupported")}
n_items = max(len(items), 1)
print(f"\nClaims checked: {len(items)}")
for k, v in counts.items():
    print(f"  {k}: {v} ({v / n_items:.0%})")
print(f"\nSaved to {OUT}")