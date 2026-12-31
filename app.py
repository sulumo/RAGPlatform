import sys
from services.retrieval.dense_retriever import DenseRetriever
from services.retrieval.retrieval_pipeline import RetrievalPipeline
from services.generation.llm_provider import LLMProvider
from services.generation.answer_generator import answer
from services.query_processing.query_rewriter import rewrite
from services.query_processing.query_router import route
from services.query_processing.query_decomposer import DecomposedRetriever

class RerankRetriever:  # gives the pipeline the same retrieve() method as DenseRetriever
    def __init__(self):
        self.pipeline = RetrievalPipeline()

    def retrieve(self, query, top_k=5):
        return self.pipeline.run(query, "rerank", top_k)[0]

use_rerank = "--rerank" in sys.argv
# Create only one retriever: local Qdrant allows a single client
retriever = RerankRetriever() if use_rerank else DenseRetriever()
llm = LLMProvider()
print("Retrieval:", "hybrid + rerank" if use_rerank else "dense")

decomposed = DecomposedRetriever(retriever, llm)  # reuses the same retriever
history = []

while question := input("\nQuestion (Enter to quit): ").strip():
    search = rewrite(question, llm, history) if history else question
    mode = route(search, llm)
    print(f"[{mode}] {search}")

    if mode == "decompose":
        text, sources = answer(search, decomposed, llm, top_k=8)
    else:
        text, sources = answer(search, retriever, llm)
    print(text, *sources, sep="\n")
    history = (history + [search])[-3:]  # last three standalone questions