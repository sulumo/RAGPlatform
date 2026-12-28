import re
from services.retrieval.dense_retriever import DenseRetriever
from services.generation.llm_provider import LLMProvider
from services.generation.answer_generator import answer

QUESTIONS = [
    "How does DPR compare with BM25?",
    "How much cloud token use does WorkX's hybrid inference save?",
    "How does Mem0 structure and update long-term memory for production AI agents?",
    "How do the approaches to agent harnesses differ across Meta-Harness, Harness^2, and Freehand?",
    "What factors govern performance as you scale up multi-agent systems, and what common failure modes emerge when coordinating multiple LLM agents?",
]

retriever, llm = DenseRetriever(), LLMProvider()
with open("experiments/support_check.md", "w", encoding="utf-8") as f:
    for q in QUESTIONS:
        text, _ = answer(q, retriever, llm)
        hits = retriever.retrieve(q, 5)  # same settings, so same chunks
        f.write(f"## {q}\n\n{text}\n\n")
        groups = re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", text)
        for n in sorted({int(x) for g in groups for x in g.split(",")}):
            if 1 <= n <= len(hits):
                p = hits[n - 1].payload
                f.write(f"### Source [{n}]: {p['chunk_id']}, p.{p['metadata']['page']}\n\n{p['text']}\n\n")
        f.write("**Verdict per claim:**\n\n---\n\n")