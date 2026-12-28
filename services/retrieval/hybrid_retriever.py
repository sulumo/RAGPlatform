import sys
from services.retrieval.dense_retriever import DenseRetriever
from services.retrieval.sparse_retriever import SparseRetriever, Hit
from services.retrieval.fusion import rrf

class HybridRetriever:
    def __init__(self):
        self.dense, self.sparse = DenseRetriever(), SparseRetriever()

    def retrieve(self, query, top_k=5, candidates=50, filters=None):
        lists = [self.dense.retrieve(query, candidates, max_per_paper=candidates, filters=filters),
                 self.sparse.retrieve(query, candidates, filters)]
        return [Hit(payload, score) for payload, score in rrf(lists, top_k=top_k)]

if __name__ == "__main__":
    for hit in HybridRetriever().retrieve(sys.argv[1]):
        p = hit.payload
        print(f"{hit.score:.4f} | {p['chunk_id']} | p.{p['metadata']['page']}")