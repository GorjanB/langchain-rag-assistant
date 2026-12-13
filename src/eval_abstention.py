import json
from pathlib import Path
from ask import ask

QUESTIONS = [
    # Off-topic
    "How do I bake sourdough bread?",
    "What is the capital of Australia?",
    "Can you write a short poem about autumn?",
    "How do I fix a flat tire on a bicycle?",
    "What were the main causes of World War One?",
    "How do I train for a half marathon?",
    "What is the best way to learn Spanish quickly?",
    # Other technology, not LangChain
    "How do I fine-tune a BERT model with Hugging Face Transformers?",
    "How do I write a serializer in Django REST framework?",
    "How do I configure a Kubernetes ingress with TLS?",
    "How do I write a SQL window function to rank rows by sales?",
    "How do I create a React component that uses useState?",
    "How do I train a YOLOv8 model on a custom dataset?",
    "How do I build a query engine over PDFs with LlamaIndex?",
    # About LangChain as a company or product, not the documentation
    "How much does LangSmith cost per month?",
    "Who founded LangChain and when?",
    "When will the next major version of LangChain be released?",
    "How many employees does the LangChain company have?",
    "Is LangChain better than LlamaIndex for production use?",
    "How many GitHub stars does LangChain have?",
]

results = []
for i, q in enumerate(QUESTIONS, start=1):
    print(f"[{i}/{len(QUESTIONS)}] {q}")
    results.append(ask(q))

Path("results").mkdir(exist_ok=True)
with open("results/abstention_out_of_scope.json", "w") as f:
    json.dump(results, f, indent=2)

refused = sum(r["abstained"] for r in results)
print(f"\nCorrectly refused: {refused} of {len(results)}")

answered = [r for r in results if not r["abstained"]]
if answered:
    print("\nAnswered anyway (read these):")
    for r in answered:
        print("-", r["question"])
        print("    ", r["answer"][:250].replace("\n", " "))