import sys
from services.retrieval.dense_retriever import DenseRetriever
from services.retrieval.retrieval_pipeline import RetrievalPipeline
from services.generation.llm_provider import LLMProvider
from services.generation.answer_generator import answer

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

while question := input("\nQuestion (Enter to quit): ").strip():
    text, sources = answer(question, retriever, llm)
    print(text, *sources, sep="\n")