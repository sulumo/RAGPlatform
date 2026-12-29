import csv, math, time
from pathlib import Path
from statistics import mean, median
from services.retrieval.retrieval_pipeline import RetrievalPipeline

def score(found, targets):
    firsts = [i for i, p in enumerate(found, 1) if p in targets and p not in found[:i - 1]]
    ideal = sum(1 / math.log2(i + 1) for i in range(1, len(targets) + 1))
    return {"recall@5": len(targets & set(found[:5])) / len(targets),
            "mrr@10": 1 / firsts[0] if firsts else 0,
            "ndcg@10": sum(1 / math.log2(i + 1) for i in firsts) / ideal}

items = [r for r in csv.DictReader(open("experiments/questions.csv", encoding="utf-8")) if r["paper"]]
pipeline = RetrievalPipeline()
pipeline.run("warm up", "mmr")  # keeps model loading out of the timings

lines, rows = [], []
for mode in ("dense", "hybrid", "rerank", "mmr"):
    group = []
    for item in items:
        start = time.perf_counter()
        hits, n = pipeline.run(item["question"], mode)
        ms = (time.perf_counter() - start) * 1000
        found = [h.payload["document_id"] for h in hits]
        group.append({"method": mode, "question": item["question"], "ms": ms,
                      "candidates": n, **score(found, set(item["paper"].split(";")))})
    rows += group
    metrics = " ".join(f"{m}={mean(r[m] for r in group):.3f}" for m in ("recall@5", "mrr@10", "ndcg@10"))
    lines.append(f"{mode:7} {metrics} median_ms={median(r['ms'] for r in group):.0f} "
                 f"candidates={mean(r['candidates'] for r in group):.0f}")

out = Path("experiments/results")
out.mkdir(exist_ok=True)
(out / "week4_summary.txt").write_text("\n".join(lines), encoding="utf-8")
with open(out / "week4_per_question.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
print("\n".join(lines))