import re, sys
from services.retrieval.dense_retriever import DenseRetriever
from services.generation.llm_provider import LLMProvider
from services.generation.prompt_templates import SYSTEM, ABSTAIN, build_prompt

def answer(question, retriever, llm, top_k=5):
    hits = retriever.retrieve(question, top_k)
    if not hits:
        return ABSTAIN, []

    text = llm.generate(SYSTEM, build_prompt(question, hits))
    groups = re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", text)
    cited = sorted({int(n) for g in groups for n in g.split(",")})

    sources, invalid = [], []
    for n in cited:
        if 1 <= n <= len(hits):
            p = hits[n - 1].payload
            sources.append(f"[{n}] {p['metadata']['title']}, p.{p['metadata']['page']} ({p['document_id']})")
        else:
            invalid.append(n)

    if not sources and ABSTAIN not in text:
        sources.append("WARNING: answer has no valid citations")
    if invalid:
        sources.append(f"WARNING: citations to nonexistent sources: {invalid}")
    return text, sources

if __name__ == "__main__":
    text, sources = answer(sys.argv[1], DenseRetriever(), LLMProvider())
    print(text, *sources, sep="\n")