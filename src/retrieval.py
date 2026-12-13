import numpy as np
import bm25s
from datasets import load_dataset
import torch
from transformers import AutoTokenizer, AutoModel

print("Loading documentation...")
corpus = load_dataset("freshstack/corpus-oct-2024", "langchain")["train"]
ids = list(corpus["_id"])
texts = list(corpus["text"])
urls = [m["url"] for m in corpus["metadata"]]

print("Building keyword index...")
_bm25 = bm25s.BM25()
_bm25.index(bm25s.tokenize(texts, stopwords="en"))

print("Loading vectors and model...")
_vecs = np.load("data/vectors.npy").astype("float32")
_owner = np.load("data/owner.npy")
_tok = AutoTokenizer.from_pretrained("BAAI/bge-small-en-v1.5")
_enc = AutoModel.from_pretrained("BAAI/bge-small-en-v1.5").eval()

def _embed(text):
    inputs = _tok(text, return_tensors="pt", truncation=True, max_length=512)
    with torch.no_grad():
        out = _enc(**inputs).last_hidden_state[:, 0]
    return torch.nn.functional.normalize(out, dim=-1)[0].numpy()


def _pack(page_indexes, scores):
    return [
        {"id": ids[i], "url": urls[i], "text": texts[i], "score": float(s)}
        for i, s in zip(page_indexes, scores)
    ]


def _bm25_ranked(question, k):
    q_tokens = bm25s.tokenize(question, stopwords="en")
    results, scores = _bm25.retrieve(q_tokens, k=k, show_progress=False)
    return [int(i) for i in results[0]], [float(s) for s in scores[0]]


def _dense_ranked(question, k):
    q = _embed(question)
    sims = _vecs @ q
    top = np.argpartition(-sims, 1000)[:1000]
    top = top[np.argsort(-sims[top])]
    seen, page_ids, page_scores = set(), [], []
    for p in top:
        page = int(_owner[p])
        if page in seen:
            continue  # keep only the best piece of each page
        seen.add(page)
        page_ids.append(page)
        page_scores.append(float(sims[p]))
        if len(page_ids) == k:
            break
    return page_ids, page_scores


def search_bm25(question, k=6):
    return _pack(*_bm25_ranked(question, k))


def search_dense(question, k=6):
    return _pack(*_dense_ranked(question, k))


def search_hybrid(question, k=6, pool=100, c=60):
    # Reciprocal rank fusion: pages ranked high by either method rise to the top
    fused = {}
    for ranked in (_bm25_ranked(question, pool)[0], _dense_ranked(question, pool)[0]):
        for rank, i in enumerate(ranked):
            fused[i] = fused.get(i, 0) + 1 / (c + rank + 1)
    best = sorted(fused.items(), key=lambda x: -x[1])[:k]
    return _pack([i for i, _ in best], [s for _, s in best])


# ask.py still uses this name; it stays on keyword search until we pick a winner
search = search_hybrid