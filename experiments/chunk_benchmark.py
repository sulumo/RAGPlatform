"""Score the three retrievers against hand-labeled chunks."""
import csv, sys
from statistics import mean
from services.retrieval.hybrid_retriever import HybridRetriever

labels = {}
for r in csv.DictReader(open("experiments/chunk_labels.csv", encoding="utf-8-sig")):
    value = r["relevant"].strip()
    if value not in ("0", "1"):
        sys.exit(f"Label every row 0 or 1 (check {r['chunk_id']}).")
    relevant = labels.setdefault(r["question"], set())
    if value == "1":
        relevant.add(r["chunk_id"])

hybrid = HybridRetriever()
methods = {
    "dense": lambda q: hybrid.dense.retrieve(q, 10, max_per_paper=10),
    "bm25": lambda q: hybrid.sparse.retrieve(q, 10),
    "hybrid": lambda q: hybrid.retrieve(q, 10),
}
scored = {q: rel for q, rel in labels.items() if rel}
print(f"Scored questions: {len(scored)} of {len(labels)}")

for name, search in methods.items():
    recall, precision, mrr = [], [], []
    for q, relevant in scored.items():
        ids = [h.payload["chunk_id"] for h in search(q)]
        found = len(relevant & set(ids[:5]))
        recall.append(found / len(relevant))
        precision.append(found / 5)
        mrr.append(next((1 / i for i, c in enumerate(ids, 1) if c in relevant), 0))
    print(f"{name:7} recall@5={mean(recall):.3f} precision@5={mean(precision):.3f} mrr@10={mean(mrr):.3f}")