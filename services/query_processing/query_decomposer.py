import re, sys

SYSTEM = """Break the question into at most 4 standalone search questions, one per line.
Each must name the system or paper it is about. If the question is already simple,
return it unchanged. No numbering or explanation."""

def decompose(question, llm, max_parts=4):
    lines = llm.generate(SYSTEM, question).splitlines()
    parts = [re.sub(r"^\s*(?:\d+[.)]|[-*•])\s*", "", x).strip() for x in lines]
    return [p for p in parts if p][:max_parts] or [question]

class DecomposedRetriever:
    def __init__(self, retriever, llm):
        self.retriever, self.llm = retriever, llm

    def retrieve(self, question, top_k=8):
        self.subquestions = decompose(question, self.llm)
        sets = [self.retriever.retrieve(q, 5) for q in self.subquestions]
        merged = {}
        for rank in range(5):  # take turns, so every subquestion gets evidence
            for hits in sets:
                if rank < len(hits) and len(merged) < top_k:
                    merged.setdefault(hits[rank].payload["chunk_id"], hits[rank])
        self.evidence = {q: [h.payload["chunk_id"] for h in hits if h.payload["chunk_id"] in merged]
                         for q, hits in zip(self.subquestions, sets)}
        return list(merged.values())

if __name__ == "__main__":
    from services.generation.llm_provider import LLMProvider
    from services.generation.answer_generator import answer
    from services.retrieval.dense_retriever import DenseRetriever

    llm = LLMProvider()
    retriever = DecomposedRetriever(DenseRetriever(), llm)
    text, sources = answer(sys.argv[1], retriever, llm, top_k=8)
    for q, ids in retriever.evidence.items():
        print(q, "->", [i[:9] + i[-4:] for i in ids])
    print(text, *sources, sep="\n")