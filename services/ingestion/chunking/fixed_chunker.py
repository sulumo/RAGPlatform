import tiktoken

from services.ingestion.schemas import Chunk, Document
from services.ingestion.parsers.cleaner import HEADING


# Initialize the tokenizer used to measure chunk sizes.
# cl100k_base is a BPE tokenizer commonly used by OpenAI models.
ENC = tiktoken.get_encoding("cl100k_base")


def chunk_fixed(doc: Document, size: int = 500, overlap: int = 0) -> list[Chunk]:

    # Ensure overlap is non-negative and smaller than the chunk size.
    # Otherwise, the sliding-window step would be invalid.
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")

    # Store the document as a continuous token sequence.
    # origin tracks the source page and section associated with each token.
    tokens, origin, section = [], [], None

    for page in doc.pages:
        for block in page.text.split("\n\n"):
            # empty blocks -> creating  no chunks (skip)
            if not block.strip():      
                continue               

            # Update the current section whenever a heading is encountered.
            # Subsequent text blocks inherit this section until another heading appears.
            if HEADING.fullmatch(block):
                section = block.removeprefix("# ")

            # Tokenize each block and append two newline characters as a separator.
            # disallowed_special=() allows special-token-like strings to be encoded
            # as ordinary text instead of raising an exception.
            ids = ENC.encode(block + "\n\n", disallowed_special=())

            # Append the encoded tokens to the document-wide token sequence.
            tokens += ids

            # Associate every token with its original page and section.
            # This allows chunk metadata to retain source information after tokenization.
            origin += [(page.number, section)] * len(ids)

    chunks = []

    # Create fixed-size sliding windows across the complete token sequence.
    # The step size is reduced by overlap so neighboring chunks share tokens.
    for index, start in enumerate(range(0, len(tokens), size - overlap)):

        # Extract at most 'size' tokens for the current chunk.
        window = tokens[start:start + size]

        # Retrieve the page and section associated with the chunk's first token.
        page_number, section_name = origin[start]

        # Decode the token window back into readable text and package it
        # with document and retrieval metadata.
        chunks.append(Chunk(
            chunk_id=f"{doc.document_id}_chunk_{index:03d}",
            document_id=doc.document_id,
            text=ENC.decode(window).strip(),
            metadata={
                "title": doc.title,
                "page": page_number,
                "section": section_name,
                "chunk_index": index,
                "token_count": len(window)
            },
        ))

        # Stop when the current window reaches the end of the document.
        if start + size >= len(tokens):
            break

    return chunks