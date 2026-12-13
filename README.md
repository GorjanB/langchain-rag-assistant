# LangChain Technical Knowledge Assistant (RAG prototype)

A command-line assistant that answers LangChain questions using only the FreshStack
LangChain corpus (49,514 documentation and source-code chunks). It cites the supporting
chunks by document ID and says so when the corpus doesn't contain enough information.

## Quick start

```
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # then put your Anthropic API key in .env
python src/build_embeddings.py    # one-off; a few minutes on a GPU (e.g. free Colab), 1h+ on CPU
python src/ask.py                 # interactive CLI; press Enter on an empty line to quit
```

`build_embeddings.py` writes `data/vectors.npy` and `data/owner.npy` (over 100 MB, not committed).

## Approach and key decisions

| Decision | Choice | Why |
|---|---|---|
| Chunking | Corpus used as provided | Chunk IDs are the citations and match the relevance judgments |
| Retrieval | Hybrid: BM25 (`bm25s`) + dense (`bge-small-en-v1.5`), merged by reciprocal rank fusion; top 6 chunks go to the LLM | Best of three methods on the dev questions |
| Dense index | Each chunk cut into 1,200-character windows (max 8); best window scores the chunk | The embedding model only reads about 512 tokens, but chunks average about 4,100 characters |
| Answering | `claude-haiku-5-5`, instructed to use only the excerpts, cite `[chunk id]`, and reply `INSUFFICIENT:` when the excerpts don't answer | Fast and cheap |
| Citation safety | Cited IDs are checked in code against the retrieved set | Catches invented IDs |
| Grading | `claude-sonnet-5-5` as judge | A different, stronger model than the answerer |
| Data split | 50 dev / 153 test (seed 42, `data/splits.json`); the test set was run once at the end | Avoids tuning on the final test |

Queries, reference answers and nuggets are used only by the evaluation code, never by the assistant.

## Results (test set, 153 questions)

**Retrieval** (against the relevance judgments; the same ordering held on dev):

| Method | Hit@10 | Recall@10 | Recall@50 |
|---|---|---|---|
| BM25 (keywords) | 0.63 | 0.17 | 0.31 |
| Dense (meaning) | 0.57 | 0.13 | 0.27 |
| **Hybrid** | **0.70** | **0.19** | **0.38** |

**Answers and citations:**

| Measure | Result |
|---|---|
| Full answers / partial answers that flag a gap / refusals | 59 (39%) / 23 (15%) / 71 (46%) |
| Key-fact coverage, all questions (refusals = 0) | 0.26 |
| Key-fact coverage, answered questions only | 0.48 |
| Cited IDs that are real retrieved pages | 218 of 220 (99%) |
| Cited claims supported by the cited page | 353 of 397 (89%); partial 8%, unsupported 3% |
| Out-of-scope questions correctly refused (20 hand-written) | 14 of 20 |
| Average time per question | 5.2 s |
| Tokens for the 153 questions | 2.0M in, 165k out (about $3 at list prices, estimated; exact spend is in the Console) |

How the metrics work: Hit@k and Recall@k use the union of the relevant chunks listed in each
question's nuggets. Key-fact coverage is the share of the question's nuggets that Sonnet
judges the answer to contain (yes = 1, partial = 0.5). Citation support is Sonnet judging
whether each cited chunk backs the claim it is attached to.

## Example answers

See `results/examples_test.md` for the full text.

- **Good:** Q77644218 explains a Pinecone deprecation warning with every claim cited.
  Q78270250 gives a fully cited fix and states what it cannot confirm.
- **Poor:** Q76422571 sounds confident and cites sources but scores 0, because the right
  pages were never retrieved. Q76174236 refuses although a relevant page was retrieved.
  Q76920387 cites a Python file for a claim about the TypeScript version.
- **Metric caveat:** Q78005051 scored 1.00, but the relevant page was not retrieved and
  the install command came from outside the excerpts (the answer admits this).

## Limitations and trade-offs

- **Retrieval is the main bottleneck.** Recall@50 is only 0.38, and the three lowest-scoring
  answered questions all had no relevant page retrieved.
- **Refusals are sometimes too cautious.** 30 of 71 refusals had a judged-relevant page
  among the 6 retrieved. Possible causes, untested: pages cut at 6,000 characters in the
  prompt, and relevance judgments that cover only part of the answer.
- **Refusal is not clean-cut.** 23 answers give partial content and also say `INSUFFICIENT`;
  my code counts them as answered. A deliberate partial-answer mode would be better.
- **The grader is only lightly validated.** I hand-checked one question and agreed with
  it. That is too small a sample to estimate grader accuracy. Answers and grader are both
  Claude models, so self-preference bias is possible.
- **Coverage is not grounding.** The key-fact score rewards content, wherever it came
  from. The model occasionally adds knowledge from outside the excerpts (flagged in Q78005051).
  The citation check covers grounding separately.
- **Citation flaws.** Some citations are attached to statements about the user's own code,
  2 IDs were invented or truncated, and the Python and JavaScript repositories get mixed.
- **The corpus is not LangChain-only.** It includes LlamaIndex, OpenAI cookbook and Azure
  sample material, so 6 of 20 out-of-scope questions were answered from incidental
  content (each flagged as not LangChain). I saw no sign of invented answers there.
- **Small and noisy.** The refusal rate was 34% on dev (50 questions) and 46% on test
  (153). The out-of-scope set is small, hand-written and was checked once.
- **Reproducibility.** Temperature was left at the API default, so reruns differ slightly.
  The committed files in `results/` are the reference outputs.
- **Embedding cut-off.** Only the first 8 windows of very long chunks are embedded; BM25
  reads the full text.
- **Cost and speed.** About 12,700 input tokens and 5 seconds per question, roughly 2 cents
  per answer. A smaller k or shorter chunks would reduce both at some cost in quality.

## Lessons learned and next steps

1. Improve retrieval first: query rewriting for long Stack Overflow questions, a
   reranker, and filtering by language (Python vs JavaScript).
2. Replace all-or-nothing refusal with an explicit partial-answer mode.
3. Test whether showing whole pages instead of the first 6,000 characters reduces
   unnecessary refusals.
4. Validate the grader on a larger hand-checked sample.

## Reproducing the evaluation

```
python src/make_split.py                  # data/splits.json (already committed)
python src/eval_retrieval.py test         # free
python src/generate_answers.py test       # calls Claude
python src/judge_answers.py test          # calls Claude
python src/eval_citations.py test         # calls Claude
python src/eval_abstention.py             # calls Claude
python src/pick_examples.py               # writes results/examples_test.md
python src/extra_checks.py
```

Use `dev` instead of `test` to run on the 50 practice questions. Total API spend for the
whole project: [fill in from the Console usage page].