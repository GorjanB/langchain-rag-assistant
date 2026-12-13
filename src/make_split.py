import json
import random
from pathlib import Path
from datasets import load_dataset

queries = load_dataset("freshstack/queries-oct-2024", "langchain")["test"]
query_ids = sorted(queries["query_id"])

random.Random(42).shuffle(query_ids)
dev, test = query_ids[:50], query_ids[50:]

Path("data").mkdir(exist_ok=True)
with open("data/splits.json", "w") as f:
    json.dump({"seed": 42, "dev": sorted(dev), "test": sorted(test)}, f, indent=2)

print(f"dev: {len(dev)} questions, test: {len(test)} questions")