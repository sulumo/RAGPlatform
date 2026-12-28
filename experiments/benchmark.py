import csv
from pathlib import Path
from statistics import mean
from services.retrieval.hybrid_retriever import HybridRetriever

hybrid = HybridRetriever()  # reuse its parts: local Qdrant allows one client
METHODS = {
    "dense": lambda q: hybrid.dense.retrieve(q, 10, max_per_paper=10),
    "bm25": lambda q: hybrid.sparse.retrieve(q, 10),
    "hybrid": lambda q: hybrid.retrieve(q, 10),
}

rows = []
for item in csv.DictReader(open("experiments/questions.csv", encoding="utf-8")):
    if not item["paper"]:
        continue  # unanswerable questions have no relevant chunks
    targets = set(item["paper"].split(";"))
    for name, search in METHODS.items():
        found = [h.payload["document_id"] for h in search(item["question"])]
        first = next((i for i, p in enumerate(found, 1) if p in targets), None)
        rows.append({
            "method": name, "type": item.get("type") or "unlabeled",
            "question": item["question"],
            "recall@5": len(targets & set(found[:5])) / len(targets),
            "precision@5": sum(p in targets for p in found[:5]) / 5,
            "mrr@10": 1 / first if first else 0,
        })

def summarize(group):
    return " ".join(f"{m}={mean(r[m] for r in group):.3f}"
                    for m in ("recall@5", "precision@5", "mrr@10"))

lines = []
for qtype in ["all"] + sorted({r["type"] for r in rows}):
    for name in METHODS:
        group = [r for r in rows if r["method"] == name and qtype in ("all", r["type"])]
        lines.append(f"{qtype:12} {name:7} n={len(group):2} {summarize(group)}")

out = Path("experiments/results")
out.mkdir(exist_ok=True)
(out / "summary.txt").write_text("\n".join(lines), encoding="utf-8")
with open(out / "per_question.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
print("\n".join(lines))