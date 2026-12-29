# Stage 2: Advanced Retrieval

**Status:** In progress. retrieval strategy (dense, sparse, hybrid) comparison completed.

## Part 1 — Sparse and hybrid retrieval

**Objective:** Test whether lexical matching complements dense semantic retrieval.

### Implemented and planned components

- **BM25 — Implemented:** `rank_bm25` over title, section, and chunk text. The tokenizer retains compound terms and their component parts.
- **Reciprocal Rank Fusion — Implemented:** RRF with `k = 60`, fusing up to 50 candidates from each retriever.
- **Metadata filters — Partial:** Document and maximum-page filters are available for dense, BM25, and hybrid retrieval. The document filter was tested; no page-filter test has been reported.
- **Qdrant native sparse vectors — Planned:** Not implemented in this stage.

### Benchmark setup

27 answerable questions; top 10 candidates; no per-paper limit; paper-level relevance; page labels ignored.

- **Recall@5:** fraction of target papers found in the top 5 results.
- **Precision@5:** fraction of the top 5 chunks that belong to a target paper.
- **MRR@10:** reciprocal rank of the first chunk belonging to a target paper.

Results are saved under `experiments/results/`.

| Question group       |   n | Method                | Recall@5 | Precision@5 | MRR@10 |
| -------------------- | --: | --------------------- | -------: | ----------: | -----: |
| All                  |  27 | Dense                 |    0.932 |       0.933 |  0.957 |
| All                  |  27 | BM25                  |    0.846 |       0.844 |  0.904 |
| All                  |  27 | Hybrid                |    0.895 |       0.941 |  0.968 |
| Acronym / model name |  11 | Dense                 |    0.879 |       1.000 |  1.000 |
| Acronym / model name |  11 | BM25                  |    0.848 |       0.982 |  1.000 |
| Acronym / model name |  11 | Hybrid                |    0.879 |       1.000 |  1.000 |
| Semantic             |   8 | Dense                 |    1.000 |       0.775 |  0.854 |
| Semantic             |   8 | BM25                  |    0.750 |       0.525 |  0.677 |
| Semantic             |   8 | Hybrid                |    0.875 |       0.800 |  0.891 |
| Terminology          |   6 | Dense                 |    0.917 |       1.000 |  1.000 |
| Terminology          |   6 | BM25                  |    0.917 |       0.967 |  1.000 |
| Terminology          |   6 | Hybrid                |    0.917 |       1.000 |  1.000 |
| Numeric              |   2 | Dense / BM25 / Hybrid |    1.000 |       1.000 |  1.000 |

Dense recall@5 is 0.932 here, rather than the 0.96 reported in the Stage 1 per-paper-limit experiment, because this comparison has no per-paper limit and does not apply page labels.

### Observations

- On the three questions where recall@5 differed, neither BM25 nor hybrid outperformed dense retrieval.
- For one question, RRF fusion lost a target paper that dense retrieval alone had retrieved.
- For the "thinking time" question, BM25 ranked a page-1 explanation third and hybrid ranked it fifth; dense retrieval's top 5 missed it. Paper-level metrics do not capture this passage-level distinction.
- The page label for that question was removed after inspecting chunks `012` and `013`, which also answer it.

**Next steps:** Verify the page filter, add passage-level relevance labels for approximately 10 questions.

---

## Part 2: Reranking and diversity (Week 4)

**Objective:** improve ordering of retrieved candidates and measure the latency cost.

### Components (Implemented)

- **Pipeline:** 30 hybrid candidates, cross-encoder reranking (`cross-encoder/ms-marco-MiniLM-L6-v2`), deduplication, optional MMR, top k.
- **Deduplication:** drops a chunk when at least 80% of five-word sequences are covered by a higher-ranked one.
- **MMR:** lambda 0.7, reranker scores rescaled to 0-1, BGE vectors for similarity.
- **Score filter:** a `min_score` option exists but was not used or evaluated.

### Benchmark

27 answerable questions, paper-level relevance. NDCG@10 counts only the first chunk of each target paper.

| Method                | Recall@5 | MRR@10 | NDCG@10 | Median latency | Candidates |
| --------------------- | -------- | ------ | ------- | -------------- | ---------- |
| Dense                 | 0.932    | 0.957  | 0.913   | 12 ms          | 10         |
| Hybrid                | 0.895    | 0.968  | 0.921   | 18 ms          | 10         |
| Hybrid + rerank       | 0.920    | 1.000  | 0.943   | 285 ms         | 30         |
| Hybrid + rerank + MMR | 0.920    | 1.000  | 0.943   | 751 ms         | 30         |

### Observations

- With reranking, every question had a target paper at rank 1. Dense kept slightly higher recall@5.
- Reranking costs about 24 times the dense median latency.
- MMR left the three metrics unchanged. Its extra time likely comes from re-embedding candidates on every query (not profiled).
- Single-query checks showed passage-level weaknesses: for the "thinking time" question, a page 1 explanation dropped out of the top 5. For DPR negative sampling, `chunk_009` fell from rank 11 to 16, and `chunk_010` was not among 30 candidates. Whether these chunks name the negative types was not verified.
- The number of chunks removed by deduplication was not measured.

### Decision

Keep dense as the app default, offer reranking as an optional higher-cost mode, and leave MMR off. The app still uses dense retrieval.
