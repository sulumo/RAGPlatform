import uuid
import atexit
from qdrant_client import QdrantClient, models

class VectorStore:
    def __init__(self, path="qdrant_data", collection="papers_bge_small"):
        self.client = QdrantClient(path=path)
        atexit.register(self.client.close)
        self.collection = collection

    def rebuild(self, chunks, vectors):
        if self.client.collection_exists(self.collection):
            self.client.delete_collection(self.collection)
        self.client.create_collection(
            self.collection,
            vectors_config=models.VectorParams(
                size=len(vectors[0]), distance=models.Distance.COSINE))
        self.client.upload_points(self.collection, [
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, c["chunk_id"])),
                vector=v.tolist(), payload=c)
            for c, v in zip(chunks, vectors)])

    def search(self, vector, top_k=5, threshold=None, filters=None):
        return self.client.query_points(
            self.collection, query=vector.tolist(), limit=top_k,
            score_threshold=threshold,
            query_filter=filters.to_qdrant() if filters else None).points