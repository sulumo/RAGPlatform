import re

from services.ingestion.schemas import Chunk
from services.ingestion.parsers.cleaner import HEADING
from services.ingestion.chunking.fixed_chunker import ENC


# Defines the order in which text is split when it exceeds the token limit.
# First attempt: sentence boundaries.
# Second attempt: whitespace boundaries, allowing oversized sentences to be split.
SPLITTERS = [
    r"(?<=[.!?])\s+",
    r"\s+"
]


def count(text):
    # Return the number of tokens in a text string using the shared tokenizer.
    return len(ENC.encode(text, disallowed_special=()))


def split(text, size, level=0):

    # Stop splitting when the text fits within the token limit
    # or when all available splitting strategies have been exhausted.
    if count(text) <= size or level == len(SPLITTERS):
        return [text]

    # Split using the current strategy, then recursively process each part
    # using the next strategy if it still exceeds the token limit.
    return [
        p
        for part in re.split(SPLITTERS[level], text)
        for p in split(part, size, level + 1)
    ]


def render(pieces):

    # Reconstruct text from individual pieces.
    # The Boolean 'new' determines whether a piece starts a new paragraph
    # (two newlines) or continues the existing paragraph (one space).
    return "".join(
        ("\n\n" if new else " ") + text
        for text, new, _, _ in pieces
    ).strip()


def pieces_of(doc, size):

    # Track the most recently encountered section heading.
    section = None

    for page in doc.pages:
        # Process paragraphs independently before applying finer splitting.
        for block in page.text.split("\n\n"):
            # empty blocks -> creating  no chunks (skip)
            if not block.strip():      
                continue     

            # Update the current section when a heading is encountered.
            if HEADING.fullmatch(block):
                section = block.removeprefix("# ")

            # Split each paragraph into pieces that individually fit
            # within the specified token limit.
            for i, part in enumerate(split(block, size)):

                # Yield each piece together with its structural metadata.
                # The Boolean indicates whether this piece begins a new paragraph.
                yield part, i == 0, page.number, section


def chunk_recursive(doc, size=500, overlap=50):

    # Store completed groups of pieces and the group currently being assembled.
    groups, current = [], []

    # Add pieces incrementally while keeping the reconstructed chunk within
    # the requested token limit.
    for piece in pieces_of(doc, size):

        # Check whether adding the next piece would exceed the chunk size.
        if current and count(render(current + [piece])) > size:

            # If the current chunk ends with a heading, temporarily remove it
            # so it can be carried into the next chunk alongside its content.
            if len(current) > 1 and HEADING.fullmatch(current[-1][0]):
                tail = [current.pop()]

            else:
                # Collect trailing pieces from the previous chunk to provide
                # contextual overlap with the next chunk.
                tail = []

                for old in reversed(current):

                    # Stop adding older pieces once the overlap token budget
                    # would be exceeded.
                    if count(render([old] + tail)) > overlap:
                        break

                    tail.insert(0, old)

                # Remove the oldest overlap pieces if necessary to ensure
                # the overlap and incoming piece fit within the chunk limit.
                while tail and count(render(tail + [piece])) > size:
                    tail.pop(0)

            # Save the completed chunk and begin the next one with the overlap.
            groups.append(current)
            current = tail

        # Add the incoming piece to the current chunk.
        current.append(piece)

    # Save any remaining pieces after processing the entire document.
    if current:
        groups.append(current)

    # Convert each group into a Chunk object with its text and metadata.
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