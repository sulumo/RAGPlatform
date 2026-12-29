"""Add rerank and MMR results to the labeled pool, keeping existing labels."""
import csv
from services.retrieval.retrieval_pipeline import RetrievalPipeline

PATH = "experiments/chunk_labels.csv"
with open(PATH, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
seen = {(r["question"], r["chunk_id"]) for r in rows}
questions = list(dict.fromkeys(r["question"] for r in rows))
pipeline, added = RetrievalPipeline(), 0

for q in questions:
    for mode in ("rerank", "mmr"):
        for hit in pipeline.run(q, mode)[0]:
            p = hit.payload
            if (q, p["chunk_id"]) not in seen:
                seen.add((q, p["chunk_id"]))
                rows.append({"question": q, "chunk_id": p["chunk_id"], "page": p["metadata"]["page"],
                             "relevant": "", "text": p["text"]})
                added += 1

with open(PATH, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
print(f"Added {added} unlabeled rows.")