import math, re, sys, unicodedata
from collections import Counter
from services.ingestion.parsers.document_parser import parse

BROKEN = re.compile(r"(\w+)-\n(\w+)")
HEADING = re.compile(r"\d+(?:\.\d+)*\.?\s+[A-Z][^=]{0,70}"
                     r"|(?i:abstract|references|appendix[^=]{0,70})|# .+")
NOISE = re.compile(r"(?i:arxiv):\s*\d{4}\.\d+.*|[\d\W]+")

def normalize_text(text):
    text = unicodedata.normalize("NFKC", text).replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(c for c in text if c in "\n\t" or unicodedata.category(c) != "Cc")
    return "\n".join(" ".join(line.split()) for line in text.split("\n"))

def repair_hyphenation(pages):
    full = "\n".join(p.text for p in pages).lower()
    vocab = set(re.findall(r"\w+(?:-\w+)*", BROKEN.sub(" ", full)))

    def join(m):
        left, right = m.groups()
        joined, hyphenated = left + right, f"{left}-{right}"
        if joined.lower() in vocab:
            return joined
        if hyphenated.lower() in vocab:
            return hyphenated
        both = left.lower() in vocab and right.lower() in vocab
        return hyphenated if both else joined

    for page in pages:
        page.text = BROKEN.sub(join, page.text)

def clean(doc):
    for page in doc.pages:
        page.text = normalize_text(page.text)
    repair_hyphenation(doc.pages)

    pages = []
    for page in doc.pages:
        blocks = [" ".join(b.split()) for b in page.text.split("\n\n")]
        pages.append([b for b in blocks if b and not NOISE.fullmatch(b)])

    repeats = Counter(b for blocks in pages for b in set(blocks[:2] + blocks[-2:]))
    limit = max(3, math.ceil(len(pages) * 0.5))
    for number, (page, blocks) in enumerate(zip(doc.pages, pages)):
        page.text = "\n\n".join(
            b for i, b in enumerate(blocks)
            if number == 0  # keeps the title on page 1
            or not ((i < 2 or i >= len(blocks) - 2) and repeats[b] >= limit))
    return doc

def headings(text):
    return [b for b in text.split("\n\n") if HEADING.fullmatch(b)]

if __name__ == "__main__":
    doc = clean(parse(sys.argv[1], "paper_001"))
    for page in doc.pages:
        for heading in headings(page.text):
            print(page.number, heading)