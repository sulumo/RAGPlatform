import re, sys
from services.query_processing.query_models import QueryPlan
from services.retrieval.fusion import rrf
from services.retrieval.sparse_retriever import Hit

SYSTEM = """Write {n} search queries that ask for exactly the same information as the question,
using other words a research paper might use. Do not add new topics, causes or methods.
One query per line, with no numbering or explanation."""

def expand(question, llm, n=3):
    lines = llm.generate(SYSTEM.format(n=n), question).splitlines()
    cleaned = [re.sub(r"^\s*(?:\d+[.)]|[-*•])\s*", "", x).strip() for x in lines]
    queries = list(dict.fromkeys([question] + [q for q in cleaned if q]))
    return QueryPlan(question, queries[:n + 1])  # the original is always searched

def multi_retrieve(plan, retriever, top_k=5, candidates=20):
    lists = [retriever.retrieve(q, candidates, max_per_paper=candidates) for q in plan.queries]
    return [Hit(payload, score) for payload, score in rrf(lists, top_k=top_k)]

if __name__ == "__main__":
    from services.generation.llm_provider import LLMProvider
    from services.retrieval.dense_retriever import DenseRetriever

    plan = expand(sys.argv[1], LLMProvider())
    print(*plan.queries, sep="\n")
    for hit in multi_retrieve(plan, DenseRetriever()):
        print(hit.payload["chunk_id"], "| p.", hit.payload["metadata"]["page"])