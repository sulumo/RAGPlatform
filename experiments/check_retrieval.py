import numpy as np
from services.embeddings.embedding_model import EmbeddingModel
from services.embeddings.embedding_service import load_chunks, embedding_text

QUESTIONS = [  # (question, expected paper; None = unanswerable)
    ("How does DPR compare with BM25?", "paper_001"),
    ("How do RAG-Sequence and RAG-Token differ?", "paper_002"),
    ("What is budget forcing?", "paper_006"),
    ("Why do multi-agent LLM systems fail?", "paper_008"),
    ("How does ToolRL design rewards for tool use?", "paper_009"),
    ("How does Mem0 update stored memories?", "paper_010"),
    ("Is chain-of-thought a faithful account of a model's reasoning?", "paper_011"),
    ("How does WorkX choose between local and cloud models?", "paper_026"),
    ("What accuracy does DPR achieve on KorQuAD?", None),
    ("What is the boiling point of liquid nitrogen?", None),
]

chunks = load_chunks()
model = EmbeddingModel()
vectors = model.embed_passages([embedding_text(c) for c in chunks])

for question, expected in QUESTIONS:
    scores = vectors @ model.embed_query(question)
    top = np.argsort(-scores)[:5]
    found = [chunks[i]["document_id"] for i in top]
    rank = found.index(expected) + 1 if expected in found else None
    print(f"{scores[top[0]]:.3f} | expected {expected} | rank {rank} | top: {found[0]} | {question}")