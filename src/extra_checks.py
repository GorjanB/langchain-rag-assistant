import json
from datasets import load_dataset

answers = json.load(open("results/answers_test.json"))
corpus_ids = set(load_dataset("freshstack/corpus-oct-2024", "langchain")["train"]["_id"])

mixed = [q for q, r in answers.items()
         if not r["abstained"] and "INSUFFICIENT" in r["answer"]]
print(f"Answers counted as 'answered' that also say INSUFFICIENT: {len(mixed)}")

merged = real_unseen = not_in_corpus = 0
for r in answers.values():
    if r["abstained"]:
        continue
    for c in r["cited_ids"]:
        if c in r["retrieved_ids"]:
            continue
        if ";" in c:
            merged += 1
        elif c in corpus_ids:
            real_unseen += 1
        else:
            not_in_corpus += 1

print(f"Cited IDs not among the retrieved pages: "
      f"{merged} merged into one bracket, "
      f"{real_unseen} real corpus pages it was never shown, "
      f"{not_in_corpus} not in the corpus at all")