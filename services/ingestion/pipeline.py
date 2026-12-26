import argparse
import json
from dataclasses import asdict
from pathlib import Path

from services.ingestion.parsers.document_parser import parse
from services.ingestion.parsers.cleaner import clean

from services.ingestion.chunking.fixed_chunker import chunk_fixed
from services.ingestion.chunking.recursive_chunker import chunk_recursive
from services.ingestion.chunking.semantic_chunker import chunk_semantic, MODEL_NAME, get_model


# Keep the available strategies in one place so the CLI and ingestion
# pipeline use the same names.
CHUNKERS = {
    "fixed": chunk_fixed,
    "recursive": chunk_recursive,
    "semantic": chunk_semantic,
}


def ingest(path: str, document_id: str | None = None):
    """
    Parse a source document and clean its extracted text.

    The returned Document is independent of the selected chunking strategy.
    This allows the same cleaned document to be chunked in multiple ways
    during experiments.
    """
    source_path = Path(path)

    if not source_path.is_file():
        raise FileNotFoundError(f"Input file not found: {source_path}")

    if document_id is None:
        document_id = source_path.stem

    document = parse(str(source_path), document_id)
    return clean(document)


def create_chunks(
    document,
    strategy: str = "recursive",
    size: int = 500,
    overlap: int = 50,
    semantic_percentile: int = 10,
    semantic_min_size: int = 100,
):
    """
    Apply the selected chunking strategy and attach experiment metadata.

    Semantic chunking uses its own grouping logic and does not currently
    accept a token-overlap parameter. Its overlap is therefore recorded as 0.
    """
    if strategy not in CHUNKERS:
        raise ValueError(
            f"Unknown chunking strategy: {strategy}. "
            f"Choose from: {', '.join(CHUNKERS)}"
        )

    if size <= 0:
        raise ValueError("Chunk size must be greater than 0.")

    if strategy != "semantic" and not 0 <= overlap < size:
        raise ValueError("Overlap must be non-negative and smaller than chunk size.")

    if strategy == "semantic":
        if not 0 <= semantic_percentile <= 100:
            raise ValueError("Semantic percentile must be between 0 and 100.")

        if semantic_min_size < 0:
            raise ValueError("Semantic minimum size cannot be negative.")

        chunks = chunk_semantic(
            document,
            size=size,
            percentile=semantic_percentile,
            min_size=semantic_min_size,
        )
        effective_overlap = 0

    else:
        chunks = CHUNKERS[strategy](
            document,
            size=size,
            overlap=overlap,
        )
        effective_overlap = overlap

    # Include the strategy in each ID so that chunks produced by different
    # strategies cannot overwrite one another in a shared vector database.
    for index, chunk in enumerate(chunks):
        chunk.chunk_id = (f"{document.document_id}_{strategy}_"
                    f"s{size}_o{effective_overlap}_chunk_{index:03d}")

        chunk.metadata.update({
            "chunking_strategy": strategy,
            "chunk_size": size,
            "chunk_overlap": effective_overlap,
        })

        if strategy == "semantic":
            chunk.metadata.update({
                "embedding_model": MODEL_NAME,
                "semantic_percentile": semantic_percentile,
                "semantic_min_size": semantic_min_size,
            })

    return chunks


def save_document(document, output_dir: Path):
    """Save the cleaned document as a JSON file."""
    output_path = output_dir / f"{document.document_id}.json"

    output_path.write_text(
        json.dumps(asdict(document), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return output_path


def save_chunks(chunks, name: str, output_dir: Path):
    """Save chunks as JSONL, with one chunk per line."""
    output_path = output_dir / f"{name}_chunks.jsonl"

    with output_path.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(
                json.dumps(asdict(chunk), ensure_ascii=False) + "\n"
            )

    return output_path


def build_parser():
    parser = argparse.ArgumentParser(
        description="Parse, clean, and chunk a document for RAG ingestion."
    )

    parser.add_argument(
        "path",
        type=Path,
        help="Path to the source PDF, DOCX, or TXT file.",
    )

    parser.add_argument(
        "--document-id",
        type=str,
        default=None,
        help="Optional document ID. Defaults to the input filename.",
    )

    parser.add_argument(
        "--strategy",
        choices=CHUNKERS.keys(),
        default="recursive",
        help="Chunking strategy to use (default: recursive).",
    )

    parser.add_argument(
        "--size",
        type=int,
        default=500,
        help="Maximum target chunk size in tokens (default: 500).",
    )

    parser.add_argument(
        "--overlap",
        type=int,
        default=50,
        help="Token overlap for fixed and recursive chunking (default: 50). "
             "Semantic chunking does not currently use overlap.",
    )

    parser.add_argument(
        "--semantic-percentile",
        type=int,
        default=10,
        help="Similarity percentile used for semantic boundaries (default: 20).",
    )

    parser.add_argument(
        "--semantic-min-size",
        type=int,
        default=200,
        help="Minimum current chunk size before a semantic boundary can "
             "create a new chunk (default: 100).",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("processed"),
        help="Directory for processed documents and chunks (default: processed).",
    )

    return parser


def main():
    args = build_parser().parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    # Parsing and cleaning happen once, regardless of the chunking strategy.
    document = ingest(args.path, args.document_id)

    document_path = save_document(document, args.output_dir)

    chunks = create_chunks(
        document=document,
        strategy=args.strategy,
        size=args.size,
        overlap=args.overlap,
        semantic_percentile=args.semantic_percentile,
        semantic_min_size=args.semantic_min_size,
    )

    overlap = 0 if args.strategy == "semantic" else args.overlap
    name = f"{document.document_id}_{args.strategy}_s{args.size}_o{overlap}"
    chunks_path = save_chunks(chunks, name, args.output_dir)

    print(f"Document: {document.title}")
    print(f"Pages: {len(document.pages)}")
    print(f"Strategy: {args.strategy}")
    print(f"Chunks: {len(chunks)}")
    print(f"Saved document: {document_path}")
    print(f"Saved chunks: {chunks_path}")


if __name__ == "__main__":
    main()