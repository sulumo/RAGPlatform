import re, sys
from dataclasses import dataclass
from rank_bm25 import BM25Okapi
from services.embeddings.embedding_service import load_chunks, embedding_text, TITLES

@dataclass
class Hit:  # same .payload and .score as a Qdrant result
    payload: dict
    score: float

def tokenize(text):
    tokens = []
    for term in re.findall(r"\w+(?:[-./]\w+)*", text.lower()):
        parts = re.split(r"[-./]", term)
        tokens += [term] + (parts if len(parts) > 1 else [])
    return tokens

class SparseRetriever:
    def __init__(self):
        self.chunks = load_chunks()
        self.index = BM25Okapi([tokenize(embedding_text(c)) for c in self.chunks])
        for c in self.chunks:  # proper titles for citations
            meta = c["metadata"]
            meta["title"] = TITLES.get(c["document_id"], meta["title"])

    def retrieve(self, query, top_k=5, filters=None):
        scores = self.index.get_scores(tokenize(query))
        hits = [Hit(self.chunks[i], float(scores[i]))
                for i in scores.argsort()[::-1]
                if scores[i] > 0 and (not filters or filters.matches(self.chunks[i]))]
        return hits[:top_k]

if __name__ == "__main__":
    for hit in SparseRetriever().retrieve(sys.argv[1]):
        p = hit.payload
        print(f"{hit.score:.2f} | {p['chunk_id']} | p.{p['metadata']['page']} | {p['text'][:100]!r}")