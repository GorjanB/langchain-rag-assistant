# explore.py
from datasets import load_dataset

corpus = load_dataset("freshstack/corpus-oct-2024", "langchain")
queries = load_dataset("freshstack/queries-oct-2024", "langchain")

print(corpus)
print(queries)

# Peek at one record from each
c = corpus[list(corpus.keys())[0]]
q = queries[list(queries.keys())[0]]
print("\nCORPUS COLUMNS:", c.column_names)
print(c[0])
print("\nQUERY COLUMNS:", q.column_names)
print({k: str(v)[:300] for k, v in q[0].items()})

# Chunk length stats
import pandas as pd
lens = pd.Series([len(x) for x in c["text"]]) if "text" in c.column_names else None
print("\nChunk length (chars):\n", lens.describe() if lens is not None else "no 'text' column")