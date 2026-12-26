import sys
from pathlib import Path

from services.ingestion.loaders.pdf_loader import load_pdf
from services.ingestion.loaders.docx_loader import load_docx
from services.ingestion.loaders.text_loader import load_text


# Maps supported file extensions to their corresponding document loaders.
# Each loader follows the same interface: (path, document_id) -> Document.
LOADERS = {
    ".pdf": load_pdf,
    ".docx": load_docx,
    ".txt": load_text
}


def parse(path: str, document_id: str):
    # Extract the file extension and convert it to lowercase
    # so that extensions such as .PDF and .Pdf are handled consistently.
    suffix = Path(path).suffix.lower()

    # Reject files whose extensions do not have a registered loader.
    if suffix not in LOADERS:
        raise ValueError(f"Unsupported file type: {suffix}")

    # Select and execute the appropriate loader based on the file extension.
    # All loaders return a standardized Document object.
    return LOADERS[suffix](path, document_id)


if __name__ == "__main__":
    # Parse the file provided as the first command-line argument.
    doc = parse(sys.argv[1], "paper_001")

    # Display the document title and the number of extracted pages.
    print(doc.title, "|", len(doc.pages), "page(s)")

    # Identify pages with unusually little extracted text.
    # These may indicate extraction problems, empty pages, or image-based content.
    for page in doc.pages:
        if len(page.text) < 200:
            print("Short page:", page.number, repr(page.text))

    # Preview the first 1,500 characters of the first extracted page.
    print(doc.pages[0].text[:1500])