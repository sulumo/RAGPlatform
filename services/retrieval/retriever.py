from services.retrieval.hybrid_retriever import HybridRetriever

class Retriever:
    def __init__(self):
        self.hybrid = HybridRetriever()

    def candidates(self, query, mode, k, filters=None):
        if mode == "dense":
            return self.hybrid.dense.retrieve(query, k, max_per_paper=k, filters=filters)
        return self.hybrid.retrieve(query, k, filters=filters)

    def embed(self, texts):
        model = self.hybrid.dense.model
        return model.model.encode([model.passage_prefix + t for t in texts],
                                  normalize_embeddings=True, show_progress_bar=False)