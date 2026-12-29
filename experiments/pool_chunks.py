"""Collect candidate chunks from all three retrievers for hand labeling."""
import csv, sys
from pathlib import Path
from services.retrieval.hybrid_retriever import HybridRetriever

PICK = ["DPR compare with BM25", "cloud token use", "Müller and Bostrom",
        "negative sampling", "Mem0 structure", "spend more time thinking",
        "intermediate reasoning steps", "their own rules",
        "RAG-Sequence and RAG-Token", "ToolRL use"]

out = Path("experiments/chunk_labels.csv")
if out.exists():
    sys.exit(f"{out} already exists; not overwriting your labels.")

questions = [r["question"] for r in csv.DictReader(open("experiments/questions.csv", encoding="utf-8"))
             if any(p in r["question"] for p in PICK)]
hybrid = HybridRetriever()

with open(out, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["question", "chunk_id", "page", "relevant", "text"])
    for q in questions:
        hits = (hybrid.dense.retrieve(q, 10, max_per_paper=10)
                + hybrid.sparse.retrieve(q, 10) + hybrid.retrieve(q, 10))
        pool = {h.payload["chunk_id"]: h.payload for h in hits}
        for chunk_id in sorted(pool):  # hides which method ranked it where
            p = pool[chunk_id]
            writer.writerow([q, chunk_id, p["metadata"]["page"], "", p["text"]])
print(f"Wrote {len(questions)} questions to {out}")