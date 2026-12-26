import re, sys, unicodedata
from services.ingestion.parsers.document_parser import parse

BROKEN = re.compile(r"(\w+)-\n(\w+)")
HEADING = re.compile(r"(\d+(\.\d+)*\.? [A-Z].{0,60}|Abstract|References|Appendix.{0,60}|# .+)")

def clean(doc):
    for page in doc.pages:
        page.text = unicodedata.normalize("NFKC", page.text)  # fixes ligatures
    full = "\n".join(p.text for p in doc.pages).lower()
    vocab = set(re.findall(r"\w+(?:-\w+)*", BROKEN.sub(" ", full)))

    def join(m):
        left, right = m.group(1), m.group(2)
        joined, hyphenated = left + right, f"{left}-{right}"
        if joined.lower() in vocab:
            return joined
        if hyphenated.lower() in vocab:
            return hyphenated
        both_words = left.lower() in vocab and right.lower() in vocab
        return hyphenated if both_words else joined

    for page in doc.pages:
        blocks = BROKEN.sub(join, page.text).split("\n\n")
        page.text = "\n\n".join(" ".join(b.split()) for b in blocks if b.strip())
    return doc

def headings(text):
    return [b for b in text.split("\n\n") if HEADING.fullmatch(b)]

if __name__ == "__main__":
    doc = clean(parse(sys.argv[1], "paper_001"))
    for page in doc.pages:
        for h in headings(page.text):
            print(page.number, h)