from pathlib import Path
import docx
from docx.table import Table

from services.ingestion.schemas import Document, Page


def load_docx(path: str, document_id: str) -> Document:
    # Open the Word document using python-docx.
    source = docx.Document(path)

    # Collect extracted paragraphs and table contents in their original document order.
    parts = []

    # Iterate over paragraphs and tables together, preserving their order in the document.
    for item in source.iter_inner_content():

        # Handle tables separately by extracting the text from each row.
        if isinstance(item, Table):

            # Extract cell text from each row and join cells using " | " as a separator.
            # This provides a simple textual representation of the table structure.
            parts += [" | ".join(c.text for c in row.cells) for row in item.rows]

        # Process paragraphs only if they contain non-whitespace text.
        elif item.text.strip():

            # Check whether the paragraph uses a heading style (e.g., Heading 1 or Heading 2).
            is_heading = item.style.name.startswith("Heading")

            # Prefix headings with Markdown's "#" marker to preserve some document structure.
            # Regular paragraphs are added without a prefix.
            parts.append(("# " if is_heading else "") + item.text)

    # Use the document's embedded title if available; otherwise, fall back to its filename.
    title = source.core_properties.title or Path(path).stem

    # Combine all extracted content into one text string, separating paragraphs and table rows.
    # DOCX files do not have fixed page boundaries in this extraction approach,
    # so the entire document is stored in a single Page with no page number.
    return Document(
        document_id,
        title,
        str(path),
        [Page(None, "\n\n".join(parts))]
    )