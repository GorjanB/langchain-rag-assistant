import time
import bm25s
from datasets import load_dataset

print("Loading documentation...")
corpus = load_dataset("freshstack/corpus-oct-2024", "langchain")["train"]
ids = list(corpus["_id"])
texts = list(corpus["text"])

print("Building search index (takes about a minute)...")
start = time.time()
tokens = bm25s.tokenize(texts, stopwords="en")
retriever = bm25s.BM25()
retriever.index(tokens)
print(f"Ready in {time.time() - start:.0f} seconds.\n")


def search(question, k=5):
    q_tokens = bm25s.tokenize(question, stopwords="en")
    results, scores = retriever.retrieve(q_tokens, k=k, show_progress=False)
    return [(int(i), float(s)) for i, s in zip(results[0], scores[0])]


while True:
    question = input("Question (or press Enter to quit): ").strip()
    if question == "" or question.lower() in ("quit", "exit"):
        break
    for rank, (i, score) in enumerate(search(question), start=1):
        print(f"\n#{rank}  score={score:.1f}")
        print("ID:  ", ids[i])
        print("URL: ", corpus[i]["metadata"]["url"])
        print("Text:", texts[i][:200].replace("\n", " "), "...")
    print()