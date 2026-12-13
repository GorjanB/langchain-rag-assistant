import re
import time
from dotenv import load_dotenv
import anthropic
from retrieval import search

load_dotenv()
client = anthropic.Anthropic()
MODEL = "claude-haiku-5-5"

SYSTEM = """You answer technical questions about LangChain using ONLY the documentation excerpts provided.
Rules:
- Use only information in the excerpts. Do not use outside knowledge.
- After each claim, cite the excerpt it came from using its ID in square brackets, for example [langchain/docs/example.md_0_1234].
- If the excerpts do not contain enough information to answer, reply with exactly "INSUFFICIENT:" followed by one sentence explaining what is missing. Do not guess.
- Be concise."""


def ask(question, k=6):
    t0 = time.time()
    chunks = search(question, k=k)
    t1 = time.time()

    context = "\n\n".join(f"[{c['id']}]\n{c['text'][:6000]}" for c in chunks)
    prompt = f"Documentation excerpts:\n\n{context}\n\nQuestion: {question}"
    reply = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    t2 = time.time()

    answer = "".join(b.text for b in reply.content if b.type == "text").strip()
    cited = [c for c in dict.fromkeys(re.findall(r"\[([^\[\]]+)\]", answer)) if "/" in c]
    return {
        "question": question,
        "answer": answer,
        "abstained": answer.startswith("INSUFFICIENT"),
        "retrieved_ids": [c["id"] for c in chunks],
        "urls": {c["id"]: c["url"] for c in chunks},
        "cited_ids": cited,
        "retrieval_seconds": round(t1 - t0, 2),
        "generation_seconds": round(t2 - t1, 2),
        "input_tokens": reply.usage.input_tokens,
        "output_tokens": reply.usage.output_tokens,
    }


if __name__ == "__main__":
    print("\nLangChain assistant ready. Press Enter on an empty line to quit.\n")
    while True:
        question = input("Question: ").strip()
        if not question:
            break

        r = ask(question)
        print("\n" + r["answer"] + "\n")

        if r["abstained"]:
            print("-> The documentation does not contain enough information.\n")
            continue

        print("Sources:")
        for c in r["cited_ids"]:
            if c in r["urls"]:
                print(f"  - {c}\n    {r['urls'][c]}")
            else:
                print(f"  - WARNING: cited ID not in retrieved set: {c}")
        print()