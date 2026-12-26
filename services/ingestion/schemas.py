from dataclasses import dataclass, field


# Represents an individual page extracted from a document.
@dataclass
class Page:
    number: int | None  # Page number (1-based); None if the source format has no pagination.
    text: str            # Text content extracted from the page.


# Represents a complete document and its extracted contents.
@dataclass
class Document:
    document_id: str              # Unique identifier used to reference the document.
    title: str                    # Document title, preferably obtained from its metadata.
    source_path: str              # Original file path, identifying where the document came from.
    pages: list[Page] = field(default_factory=list)  # Extracted pages; default_factory creates a separate empty list for each document.

@dataclass
class Chunk:
    chunk_id: str       # Unique identifier assigned to this individual text chunk.
    document_id: str    # Identifier of the source document this chunk belongs to.
    text: str            # Actual text content stored in the chunk for embedding and retrieval.
    metadata: dict       # Additional information about the chunk, such as page number, section heading, or source location.
