from pathlib import Path
import docx
from docx.table import Table
from services.ingestion.schemas import Document, Page

def load_docx(path: str, document_id: str) -> Document:
    source = docx.Document(path)
    parts = []
    for item in source.iter_inner_content():  # keeps paragraph/table order
        if isinstance(item, Table):
            parts += [" | ".join(c.text for c in row.cells) for row in item.rows]
        elif item.text.strip():
            is_heading = item.style.name.startswith("Heading")
            parts.append(("# " if is_heading else "") + item.text)
    title = source.core_properties.title or Path(path).stem
    return Document(document_id, title, str(path), [Page(None, "\n\n".join(parts))])