"""Score the retrieval methods against hand-labeled chunks."""
import csv, math, sys
from statistics import mean
from services.retrieval.retrieval_pipeline import RetrievalPipeline

labels = {}
for r in csv.DictReader(open("experiments/chunk_labels.csv", encoding="utf-8-sig")):
    value = r["relevant"].strip()
    if value not in ("0", "1"):
        sys.exit(f"Label every row 0 or 1 (check {r['chunk_id']}).")
    relevant = labels.setdefault(r["question"], set())
    if value == "1":
        relevant.add(r["chunk_id"])

pipeline = RetrievalPipeline()
methods = {m: (lambda q, m=m: pipeline.run(q, m)[0]) for m in ("dense", "hybrid", "rerank", "mmr")}
methods["bm25"] = lambda q: pipeline.retriever.hybrid.sparse.retrieve(q, 10)
scored = {q: rel for q, rel in labels.items() if rel}
ceiling = mean(min(5, len(rel)) / len(rel) for rel in scored.values())
print(f"Scored questions: {len(scored)} of {len(labels)} | best possible recall@5: {ceiling:.3f}")

for name, search in methods.items():
    recall, precision, mrr, ndcg = [], [], [], []
    for q, relevant in scored.items():
        ids = [h.payload["chunk_id"] for h in search(q)][:10]
        gains = [c in relevant for c in ids]
        found = sum(gains[:5])
        recall.append(found / len(relevant))
        precision.append(found / 5)
        mrr.append(next((1 / i for i, g in enumerate(gains, 1) if g), 0))
        dcg = sum(g / math.log2(i + 1) for i, g in enumerate(gains, 1))
        ideal = sum(1 / math.log2(i + 1) for i in range(1, min(10, len(relevant)) + 1))
        ndcg.append(dcg / ideal)
    print(f"{name:7} recall@5={mean(recall):.3f} precision@5={mean(precision):.3f} "
          f"mrr@10={mean(mrr):.3f} ndcg@10={mean(ndcg):.3f}")