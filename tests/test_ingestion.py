import json

import docx
import numpy as np
import pymupdf
import pytest

from services.ingestion.schemas import Document, Page
from services.ingestion.parsers.document_parser import parse
from services.ingestion.parsers.cleaner import clean
from services.ingestion.chunking import semantic_chunker
from services.ingestion.chunking.fixed_chunker import chunk_fixed
from services.ingestion.chunking.recursive_chunker import chunk_recursive
from services.ingestion.chunking.semantic_chunker import chunk_semantic
from services.ingestion.pipeline import ingest, create_chunks, save_document, save_chunks


# Helpers

def make_document(*texts):
    """Build a document with one page per text."""
    pages = [Page(number, text) for number, text in enumerate(texts, start=1)]
    return Document("d1", "Test Document", "test.txt", pages)


def sample_document():
    """Enough text to force several chunks at a small size."""
    return make_document("\n\n".join(["Retrieval finds relevant passages. " * 10] * 5))


class FakeEmbeddingModel:
    """Identical vectors, so only the size limit splits the text."""

    def encode(self, sentences, normalize_embeddings=True):
        return np.tile(np.array([[1.0, 0.0]], dtype=np.float32), (len(sentences), 1))


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    """Keep every test independent of model downloads."""
    monkeypatch.setattr(semantic_chunker, "get_model", FakeEmbeddingModel)


# Loaders

def test_load_txt(tmp_path):
    source = tmp_path / "sample.txt"
    source.write_text("Hello TXT", encoding="utf-8")

    pages = parse(str(source), "d1").pages

    assert len(pages) == 1
    assert pages[0].text == "Hello TXT"
    assert pages[0].number is None


def test_load_docx(tmp_path):
    source = tmp_path / "sample.docx"
    word = docx.Document()
    word.add_heading("Introduction", level=1)
    table = word.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "First"
    table.cell(0, 1).text = "Second"
    word.save(source)

    text = parse(str(source), "d1").pages[0].text

    assert "# Introduction" in text
    assert "First | Second" in text


def test_load_pdf(tmp_path):
    source = tmp_path / "sample.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((72, 72), "Hello PDF")
        pdf.save(source)

    pages = parse(str(source), "d1").pages

    assert len(pages) == 1
    assert "Hello PDF" in pages[0].text
    assert pages[0].number == 1


def test_unsupported_file_type(tmp_path):
    with pytest.raises(ValueError):
        parse(str(tmp_path / "sample.csv"), "d1")


# Cleaner

def test_cleaner_repairs_hyphenation():
    document = make_document("Share publicly. It is pub-\nlicly known.")

    assert "It is publicly known" in clean(document).pages[0].text


def test_cleaner_removes_arxiv_stamp_but_keeps_wrapped_numbers():
    document = make_document(
        "Proposed by Smith (\n2020).\n\narXiv:2501.19393v3 [cs.CL] 1 Mar 2025"
    )

    text = clean(document).pages[0].text

    assert "2020)." in text
    assert "arXiv" not in text


# Chunkers

@pytest.mark.parametrize("chunker", [chunk_fixed, chunk_recursive])
def test_fixed_and_recursive_respect_size(chunker):
    chunks = chunker(sample_document(), size=80, overlap=10)

    assert len(chunks) > 1
    assert all(c.metadata["token_count"] <= 80 for c in chunks)


def test_semantic_respects_size_and_keeps_all_words():
    document = sample_document()

    chunks = chunk_semantic(document, size=80)

    assert len(chunks) > 1
    assert all(c.metadata["token_count"] <= 80 for c in chunks)
    assert " ".join(c.text for c in chunks).split() == document.pages[0].text.split()


@pytest.mark.parametrize("chunker", [chunk_fixed, chunk_recursive, chunk_semantic])
def test_empty_document_returns_no_chunks(chunker):
    assert chunker(make_document("")) == []


def test_multi_page_text_is_kept():
    document = make_document(
        "The first page discusses retrieval systems.",
        "The second page discusses language models.",
    )

    chunks = chunk_recursive(document, size=100, overlap=0)
    combined = " ".join(c.text for c in chunks)

    assert "retrieval systems" in combined
    assert "language models" in combined
    assert chunks[0].metadata["page"] == 1


# Pipeline

@pytest.mark.parametrize("strategy", ["fixed", "recursive", "semantic"])
def test_chunk_metadata(strategy):
    document = sample_document()

    chunks = create_chunks(document, strategy=strategy, size=80, overlap=10)

    assert chunks
    for index, chunk in enumerate(chunks):
        assert chunk.document_id == "d1"
        assert chunk.metadata["title"] == "Test Document"
        assert chunk.metadata["chunking_strategy"] == strategy
        assert chunk.metadata["chunk_size"] == 80
        assert chunk.metadata["chunk_index"] == index
        assert chunk.metadata["token_count"] > 0
        assert chunk.chunk_id.startswith(f"d1_{strategy}_")


def test_semantic_metadata():
    chunks = create_chunks(
        sample_document(),
        strategy="semantic",
        size=80,
        semantic_percentile=20,
        semantic_min_size=40,
    )

    assert chunks
    for chunk in chunks:
        assert chunk.metadata["chunk_overlap"] == 0
        assert chunk.metadata["embedding_model"] == semantic_chunker.MODEL_NAME
        assert chunk.metadata["semantic_percentile"] == 20
        assert chunk.metadata["semantic_min_size"] == 40


@pytest.mark.parametrize(
    "options",
    [{"strategy": "recursive", "size": 100, "overlap": 100}, {"strategy": "unknown"}],
)
def test_invalid_options_are_rejected(options):
    with pytest.raises(ValueError):
        create_chunks(sample_document(), **options)


def test_ingest_parses_and_cleans(tmp_path):
    source = tmp_path / "sample.txt"
    source.write_text("Retrieval uses external knowledge.", encoding="utf-8")

    document = ingest(str(source))

    assert document.document_id == "sample"
    assert "external knowledge" in document.pages[0].text


def test_save_document(tmp_path):
    saved = json.loads(save_document(sample_document(), tmp_path).read_text(encoding="utf-8"))

    assert saved["document_id"] == "d1"
    assert saved["title"] == "Test Document"
    assert len(saved["pages"]) == 1


def test_save_chunks(tmp_path):
    chunks = create_chunks(sample_document(), size=80, overlap=10)

    path = save_chunks(chunks, "d1_recursive", tmp_path)
    lines = path.read_text(encoding="utf-8").splitlines()

    assert path.name == "d1_recursive_chunks.jsonl"
    assert len(lines) == len(chunks)
    assert json.loads(lines[0])["metadata"]["chunking_strategy"] == "recursive"