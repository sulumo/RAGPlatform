import sys, time
from sentence_transformers import CrossEncoder
from services.embeddings.embedding_service import embedding_text
from services.retrieval.sparse_retriever import Hit

class Reranker:
    def __init__(self, name="cross-encoder/ms-marco-MiniLM-L6-v2"):
        self.model = CrossEncoder(name)

    def rerank(self, query, hits, top_k=5):
        if not hits:
            return []
        scores = self.model.predict([(query, embedding_text(h.payload)) for h in hits])
        ranked = sorted(zip(hits, scores), key=lambda pair: pair[1], reverse=True)
        return [Hit(h.payload, float(s)) for h, s in ranked[:top_k]]

if __name__ == "__main__":
    from services.retrieval.hybrid_retriever import HybridRetriever
    query = sys.argv[1]
    retriever, reranker = HybridRetriever(), Reranker()

    candidates = retriever.retrieve(query, top_k=30)
    before = {h.payload["chunk_id"]: i for i, h in enumerate(candidates, 1)}

    start = time.perf_counter()
    results = reranker.rerank(query, candidates)
    seconds = time.perf_counter() - start

    for rank, hit in enumerate(results, 1):
        chunk_id = hit.payload["chunk_id"]
        print(f"{rank} (was {before[chunk_id]:2}) | {hit.score:6.2f} | {chunk_id}")
    print(f"Reranked {len(candidates)} chunks in {seconds:.2f}s")