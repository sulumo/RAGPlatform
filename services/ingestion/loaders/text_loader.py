from pathlib import Path
from services.ingestion.schemas import Document, Page

def load_text(path: str, document_id: str) -> Document:
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    return Document(document_id, Path(path).stem, str(path), [Page(None, text)])