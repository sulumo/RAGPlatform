import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean
from services.ingestion.pipeline import ingest, create_chunks, save_chunks

out = Path("processed/experiment")
out.mkdir(parents=True, exist_ok=True)
configs = [(s, size, pct) for size in (300, 500, 800)
           for s in ("fixed", "recursive") for pct in (0, 10, 20)]
configs += [("semantic", size, 0) for size in (300, 500, 800)]
rows = []

for path in sorted(Path("papers10").glob("*.pdf")):
    print("Processing", path.name)
    doc = ingest(str(path))
    paragraphs = [b for p in doc.pages for b in p.text.split("\n\n") if len(b) > 200]

    for strategy, size, pct in configs:
        chunks = create_chunks(doc, strategy, size=size, overlap=size * pct // 100)
        save_chunks(chunks, f"{doc.document_id}_{strategy}_s{size}_o{pct}pct", out)
        rows.append({
            "paper": doc.document_id, "strategy": strategy,
            "size": size, "overlap_pct": pct, "chunks": len(chunks),
            "avg_tokens": mean(c.metadata["token_count"] for c in chunks),
            "clean_end_pct": 100 * mean(c.text.endswith((".", "?", "!", "”")) for c in chunks),
            "whole_paragraph_pct": 100 * mean(any(p in c.text for c in chunks) for p in paragraphs),
        })

with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

groups = defaultdict(list)
for r in rows:
    groups[(r["strategy"], r["size"], r["overlap_pct"])].append(r)

print("strategy   size overlap | chunks tokens clean_end% whole_para%")
for (strategy, size, pct), g in groups.items():
    values = [mean(r[k] for r in g) for k in
              ("chunks", "avg_tokens", "clean_end_pct", "whole_paragraph_pct")]
    print(f"{strategy:10} {size:4} {pct:6}% |", " ".join(f"{v:8.1f}" for v in values))