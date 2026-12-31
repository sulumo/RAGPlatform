import csv, time
from pathlib import Path
from statistics import mean
from services.generation.llm_provider import LLMProvider
from services.generation.answer_generator import answer
from services.retrieval.dense_retriever import DenseRetriever
from services.query_processing.query_rewriter import rewrite
from services.query_processing.query_expander import expand, multi_retrieve
from services.query_processing.query_decomposer import DecomposedRetriever

llm, dense = LLMProvider(), DenseRetriever()
decomposed = DecomposedRetriever(dense, llm)

class Fixed:  # answer from exactly the chunks that were scored
    def __init__(self, hits): self.hits = hits
    def retrieve(self, question, top_k=8): return self.hits[:top_k]

def run(method, question, history):
    if method == "original":
        return question, dense.retrieve(question, 8)
    search = rewrite(question, llm, history)
    if method == "rewritten":
        return search, dense.retrieve(search, 8)
    if method == "multi":
        return search, multi_retrieve(expand(search, llm), dense, top_k=8)
    return search, decomposed.retrieve(search, 8)

items = list(csv.DictReader(open("experiments/complex_questions.csv", encoding="utf-8")))
out = Path("experiments/results")
out.mkdir(exist_ok=True)
rows = []
for item in items:
    history = [h for h in (item["history"] or "").split(";") if h]
    targets = set(item["paper"].split(";"))
    for method in ("original", "rewritten", "multi", "decomposed"):
        start = time.perf_counter()
        search, hits = run(method, item["question"], history)
        text, sources = answer(search, Fixed(hits), llm, top_k=8)
        found = {h.payload["document_id"] for h in hits}
        rows.append({"method": method, "question": item["question"], "search": search,
                     "recall": len(targets & found) / len(targets),
                     "cited": bool(sources) and not any("WARNING" in s for s in sources),
                     "seconds": round(time.perf_counter() - start, 1),
                     "answer": text, "score_0_to_2": ""})

with open(out / "query_methods.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

for method in ("original", "rewritten", "multi", "decomposed"):
    g = [r for r in rows if r["method"] == method]
    print(f"{method:10} recall@8={mean(r['recall'] for r in g):.3f} "
          f"cited={sum(r['cited'] for r in g)}/{len(g)} seconds={mean(r['seconds'] for r in g):.1f}")