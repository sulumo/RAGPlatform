import sys
from pathlib import Path
from services.ingestion.loaders.pdf_loader import load_pdf
from services.ingestion.loaders.docx_loader import load_docx
from services.ingestion.loaders.text_loader import load_text

LOADERS = {".pdf": load_pdf, ".docx": load_docx, ".txt": load_text}

def parse(path: str, document_id: str):
    suffix = Path(path).suffix.lower()
    if suffix not in LOADERS:
        raise ValueError(f"Unsupported file type: {suffix}")
    return LOADERS[suffix](path, document_id)

if __name__ == "__main__":
    doc = parse(sys.argv[1], "paper_001")
    print(doc.title, "|", len(doc.pages), "page(s)")
    for page in doc.pages:
        if len(page.text) < 200:
            print("Short page:", page.number, repr(page.text))
    print(doc.pages[0].text[:1500])