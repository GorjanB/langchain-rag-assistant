"""Builds data/vectors.npy and data/owner.npy.
Runs in a few minutes on a GPU (e.g. free Google Colab) and in an hour or more on a CPU."""
import numpy as np
import torch
from datasets import load_dataset
from sentence_transformers import SentenceTransformer

WINDOW = 1200    # characters per piece
MAX_PIECES = 8   # cap per page so huge files don't dominate

corpus = load_dataset("freshstack/corpus-oct-2024", "langchain")["train"]

pieces, owner = [], []
for idx, text in enumerate(corpus["text"]):
    text = text.strip()
    if not text:
        continue
    for start in range(0, min(len(text), WINDOW * MAX_PIECES), WINDOW):
        pieces.append(text[start:start + WINDOW])
        owner.append(idx)
print(len(pieces), "pieces")

device = "cuda" if torch.cuda.is_available() else "cpu"
model = SentenceTransformer("BAAI/bge-small-en-v1.5", device=device)
model.max_seq_length = 512
vectors = model.encode(pieces, batch_size=128, normalize_embeddings=True,
                       show_progress_bar=True)

np.save("data/vectors.npy", vectors.astype("float16"))
np.save("data/owner.npy", np.array(owner, dtype="int32"))
print("Saved", vectors.shape)