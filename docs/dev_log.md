# Development Log

This log records brief stage-level summaries and points to the detailed stage notes for implementations, configurations, and metrics: [Stage 1: Baseline RAG](stages/stage01_baseline.md) and [Stage 2: Advanced Retrieval](stages/stage02_advanced_retrieval.md). Because evaluation conditions change across stages, metrics should not be compared directly unless setups match.

## Stage summaries

- **Stage 1 (Baseline RAG):** Implemented ingestion/chunking (PyMuPDF, `python-docx`, cleaning, fixed/sliding, recursive, and semantic chunking), dense retrieval (`BAAI/bge-small-en-v1.5`, Qdrant local cosine), `llama3.2` generation with citations, and baseline evaluation (`hit@1`/`@5`/`@10`, abstention, citation checks, and a small claim-support audit). See [stage01_baseline.md](stages/stage01_baseline.md) for chunking ablations, model/limit tables, and prompt-revision details.
- **Stage 2 (Advanced Retrieval):** Completed comparison of dense, BM25 (`rank_bm25`), and RRF hybrid retrieval (`k=60`) on 27 answerable questions under `experiments/results/`. See [stage02_advanced_retrieval.md](stages/stage02_advanced_retrieval.md) for group metrics and passage-level observations.

## Benchmark and corpus notes

- The corpus is described as 25 collected arXiv papers in the earlier snapshot and 26 papers in the current note; confirm the exact paper count in the indexed snapshot before treating a single figure as final.
- The Stage 1 indexed run had 2,222 chunks (350/35 recursive) before bibliography filtering and 2,006 after filtering; a 250/25 comparison produced 3,049 chunks.
- The evaluation set has 33 manually prepared questions (27 answerable, 6 unanswerable, including multi-paper queries and acronym/model, terminology, semantic, and numeric groups), with page labels treated inconsistently across runs (e.g., removed for the "thinking time" question after chunks `012` and `013` were also found to answer it).
- Answerable and unanswerable top dense-retrieval scores overlapped (`0.698` min answerable vs. `0.849` max unanswerable), so no score threshold was used.
- Keep questions and labels versioned, and treat results as exploratory rather than held-out given iterative tuning and remaining limitations tracked in `limitations.md`.
