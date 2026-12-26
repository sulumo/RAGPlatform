from pathlib import Path
from services.ingestion.schemas import Document, Page


def load_text(path: str, document_id: str) -> Document:
    # Read the entire text file using UTF-8 encoding.
    # utf-8-sig also handles files containing a UTF-8 Byte Order Mark (BOM).
    # errors="replace" substitutes invalid characters instead of raising a decoding error.
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")

    # Plain text files have no inherent page structure, so store the entire content
    # as a single Page with None as its page number.
    # Use the filename (without extension) as the document title.
    return Document(
        document_id,
        Path(path).stem,
        str(path),
        [Page(None, text)]
    )