from dataclasses import dataclass
from qdrant_client import models

@dataclass
class Filters:
    document_ids: list[str] | None = None
    max_page: int | None = None

    def matches(self, payload):
        page = payload["metadata"]["page"]
        if self.document_ids and payload["document_id"] not in self.document_ids:
            return False
        return self.max_page is None or (page is not None and page <= self.max_page)

    def to_qdrant(self):
        must = []
        if self.document_ids:
            must.append(models.FieldCondition(
                key="document_id", match=models.MatchAny(any=self.document_ids)))
        if self.max_page is not None:
            must.append(models.FieldCondition(
                key="metadata.page", range=models.Range(lte=self.max_page)))
        return models.Filter(must=must) if must else None