from sentence_transformers import SentenceTransformer

PREFIXES = {  # (query, passage)
    "BAAI/bge-small-en-v1.5": ("Represent this sentence for searching relevant passages: ", ""),
    "intfloat/multilingual-e5-small": ("query: ", "passage: "),
}

class EmbeddingModel:
    def __init__(self, name="BAAI/bge-small-en-v1.5"):
        self.query_prefix, self.passage_prefix = PREFIXES[name]
        self.model = SentenceTransformer(name)

    def embed_passages(self, texts):
        return self.model.encode([self.passage_prefix + t for t in texts],
                                 normalize_embeddings=True, show_progress_bar=True)

    def embed_query(self, query):
        return self.model.encode(self.query_prefix + query, normalize_embeddings=True)

    def is_truncated(self, text):
        ids = self.model.tokenizer.encode(self.passage_prefix + text)
        return len(ids) > self.model.max_seq_length