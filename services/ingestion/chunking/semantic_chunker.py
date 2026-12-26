import re
import numpy as np

from sentence_transformers import SentenceTransformer
from services.ingestion.schemas import Chunk
from services.ingestion.parsers.cleaner import HEADING
from services.ingestion.chunking.recursive_chunker import count, split, render
from functools import lru_cache

# Load a pretrained sentence-transformer model for generating semantic embeddings.
# all-MiniLM-L6-v2 produces 384-dimensional sentence embeddings.
MODEL_NAME = "all-MiniLM-L6-v2"

@lru_cache(maxsize=1)
def get_model():
    return SentenceTransformer(MODEL_NAME)


def sentences(doc, size):

    # Maintain the current section so that each sentence inherits
    # the heading under which it appears.
    section = None

    for page in doc.pages:
        for block in page.text.split("\n\n"):

            if not block.strip():
                continue
    
            # Detect headings and update the current section.
            heading = HEADING.fullmatch(block)

            if heading:
                section = block.removeprefix("# ")

            # Keep headings intact; split ordinary paragraphs into sentences.
            # Sentence boundaries are identified using punctuation followed by whitespace.
            parts = (
                [block]
                if heading
                else re.split(r"(?<=[.!?])\s+", block)
            )

            # Apply recursive splitting to oversized sentences.
            # Starting at level 1 skips sentence splitting because the paragraph
            # has already been divided into sentences.
            pieces = [
                p
                for part in parts
                for p in split(part, size, level=1)
            ]

            # Yield each sentence or smaller piece with its page and section metadata.
            for i, piece in enumerate(pieces):
                yield piece, i == 0, page.number, section


def chunk_semantic(doc, size=500, percentile=20, min_size=100):

    # Materialize the generated pieces because semantic comparison
    # requires access to neighboring sentences.
    items = list(sentences(doc, size))

    # Return an empty list if the document contains no extractable text.
    if not items:
        return []

    # Convert every sentence or piece into a normalized semantic embedding.
    # Normalization allows cosine similarity to be calculated using dot products.
    vectors = get_model().encode(
        [x[0] for x in items],
        normalize_embeddings=True
    )

    # Calculate cosine similarity between consecutive pieces.
    # Lower scores indicate potentially weaker semantic relationships.
    similarity = (vectors[:-1] * vectors[1:]).sum(axis=1)

    # Use a percentile of the observed similarities as the topic-change threshold.
    # Similarity scores below this threshold indicate potential topic boundaries.
    threshold = (
        np.percentile(similarity, percentile)
        if len(similarity)
        else 0
    )

    # Initialize the first semantic chunk with the first available piece.
    groups = [[items[0]]]

    # Compare each incoming piece with the piece immediately preceding it.
    for item, score in zip(items[1:], similarity):

        current = groups[-1]

        # Check whether adding the incoming piece would exceed the token limit.
        too_big = count(render(current + [item])) > size

        # Identify a potential topic transition.
        # Only create a boundary if the current chunk has reached a minimum size.
        new_topic = (
            score < threshold
            and count(render(current)) >= min_size
        )

        # Detect whether the incoming piece starts a new section.
        new_section = item[3] != current[-1][3]  # section label changed

        # Detect whether the current chunk ends with a heading.
        # This helps prevent a heading from being separated from its content.
        after_heading = bool(HEADING.fullmatch(current[-1][0]))

        # Start a new chunk if the size limit is reached or a meaningful
        # topic/section boundary is detected.
        # Avoid splitting immediately after a heading.
        if too_big or (not after_heading and (new_topic or new_section)):
            groups.append([item])
        else:
            current.append(item)

    # Convert semantic groups into Chunk objects with source and retrieval metadata.
    return [
        Chunk(
            f"{doc.document_id}_chunk_{i:03d}",
            doc.document_id,
            render(g),
            {
                "title": doc.title,
                "page": g[0][2],
                "section": g[0][3],
                "chunk_index": i,
                "token_count": count(render(g))
            }
        )
        for i, g in enumerate(groups)
    ]