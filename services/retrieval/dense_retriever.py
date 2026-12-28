import sys
from services.embeddings.embedding_model import EmbeddingModel
from services.embeddings.embedding_service import load_chunks, embedding_text, TITLES
from services.retrieval.vector_store import VectorStore

class DenseRetriever:
    def __init__(self):
        self.model = EmbeddingModel()
        self.store = VectorStore()

    def index(self):
        chunks = load_chunks()
        vectors = self.model.embed_passages([embedding_text(c) for c in chunks])
        for c in chunks:  # store the proper title for citations
            meta = c["metadata"]
            meta["title"] = TITLES.get(c["document_id"], meta["title"])
        self.store.rebuild(chunks, vectors)
        print("Indexed", len(chunks), "chunks")

    def retrieve(self, query, top_k=5, threshold=None, max_per_paper=5, filters=None):
        candidates = self.store.search(self.model.embed_query(query), 50, threshold, filters)
        used, keep = {}, []
        for hit in candidates:
            paper = hit.payload["document_id"]
            if used.get(paper, 0) < max_per_paper:
                used[paper] = used.get(paper, 0) + 1
                keep.append(hit)
        return keep[:top_k]

if __name__ == "__main__":
    retriever = DenseRetriever()
    if sys.argv[1] == "index":
        retriever.index()
    else:
        for hit in retriever.retrieve(sys.argv[1]):
            meta = hit.payload["metadata"]
            print(f"{hit.score:.3f} | {hit.payload['document_id']} | p.{meta['page']} | {meta['section']}")