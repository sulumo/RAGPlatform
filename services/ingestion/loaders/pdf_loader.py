import sys
from pathlib import Path

import pymupdf

from services.ingestion.schemas import Document, Page


def load_pdf(path: str, document_id: str) -> Document:
    # Open the PDF using a context manager, which automatically closes it after extraction.
    with pymupdf.open(path) as pdf:

        # Use the PDF's embedded title if available; otherwise, use its filename without the extension.
        title = pdf.metadata.get("title") or Path(path).stem

        pages = []

        # Iterate through every PDF page, numbering them from 1 instead of Python's default 0.
        for number, page in enumerate(pdf, start=1):

            # Extract page content as text blocks, where each block contains text and layout information.
            blocks = page.get_text("blocks")

            # Keep only text blocks (type 0), remove surrounding whitespace,
            # and separate individual blocks with two newline characters.
            # In each block, index 4 contains the extracted text and index 6 identifies its type.
            text = "\n\n".join(
                b[4].strip() for b in blocks if b[6] == 0
            )

            # Store the page number and its extracted text in a Page object.
            pages.append(Page(number, text))

    # Package the document metadata and all extracted pages into a Document object.
    return Document(document_id, title, str(path), pages)


if __name__ == "__main__":
    # Read the PDF path from the command-line arguments and assign it a document identifier.
    doc = load_pdf(sys.argv[1], "paper_001")

    # Display basic extraction results for verification.
    print("Title:", doc.title)
    print("Pages:", len(doc.pages))

    # Preview the first 1,500 characters extracted from the first page.
    print(doc.pages[0].text[:1500])