import json, sys, re
import numpy as np

from pathlib import Path
from services.embeddings.embedding_model import EmbeddingModel

# Titles for papers whose PDF has no useful title

TITLES = {
    "paper_001": "Dense Passage Retrieval for Open-Domain Question Answering",
    "paper_002": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
    "paper_003": "Very Large-Scale Multi-Agent Simulation in AgentScope",
    "paper_009": "ToolRL: Reward is All Tool Learning Needs",
    "paper_010": "Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory",
}

def is_bibliography(chunk):
    years = re.findall(r"\b(?:19|20)\d{2}[a-z]?\b", chunk["text"])
    return chunk["metadata"]["section"] == "References" and len(years) >= 5

def load_chunks(pattern="processed/chunks_s350/*_recursive_s350_o35_chunks.jsonl"):
    chunks = [json.loads(line) for path in sorted(Path().glob(pattern))
              for line in path.open(encoding="utf-8")]
    return [c for c in chunks if not is_bibliography(c)]

def embedding_text(chunk):
    meta = chunk["metadata"]
    title = TITLES.get(chunk["document_id"], meta["title"])
    return f"{meta['title']} | {meta['section'] or ''}\n{chunk['text']}"

if __name__ == "__main__":
    chunks = load_chunks()
    model = EmbeddingModel()
    texts = [embedding_text(c) for c in chunks]
    print("Truncated:", sum(map(model.is_truncated, texts)), "of", len(texts))

    vectors = model.embed_passages(texts)
    scores = vectors @ model.embed_query(sys.argv[1])  # cosine, as both are normalized
    print("Shape:", vectors.shape)
    for i in np.argsort(-scores)[:5]:
        meta = chunks[i]["metadata"]
        title = TITLES.get(chunks[i]["document_id"], meta["title"])
        print(f"\n{scores[i]:.3f} | {meta['title']} | p.{meta['page']} | {meta['section']}")
        print(chunks[i]["text"][:200])