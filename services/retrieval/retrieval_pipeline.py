from services.embeddings.embedding_service import embedding_text
from services.retrieval.retriever import Retriever
from services.retrieval.reranker import Reranker
from services.retrieval.deduplication import deduplicate
from services.retrieval.mmr import mmr

class RetrievalPipeline:
    def __init__(self):
        self.retriever, self.reranker = Retriever(), Reranker()

    def run(self, query, mode, top_k=10, filters=None, min_score=None):
        if mode in ("dense", "hybrid"):
            hits = self.retriever.candidates(query, mode, top_k, filters)
            return hits, len(hits)

        found = self.retriever.candidates(query, "hybrid", 30, filters)
        hits = deduplicate(self.reranker.rerank(query, found, top_k=len(found)))
        if min_score is not None:
            hits = [h for h in hits if h.score >= min_score]
        if mode == "mmr" and hits:
            vectors = self.retriever.embed([embedding_text(h.payload) for h in hits])
            return mmr(hits, vectors, top_k), len(found)
        return hits[:top_k], len(found)