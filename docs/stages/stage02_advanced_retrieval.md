# Stage 2: Advanced Retrieval

**Status:** Implemented and benchmarked.

This stage investigates whether sparse retrieval, hybrid search, cross-encoder reranking, and diversity-based selection improve retrieval quality over dense search. Evaluation is conducted at both paper and passage levels to distinguish finding the correct source document from retrieving the specific evidence needed to answer a question.

## Part 1 — Sparse and Hybrid Retrieval

**Objective:** Test whether lexical matching complements dense semantic retrieval.

### Implemented Components

- **BM25 — Implemented:** Uses `rank_bm25` over title, section, and chunk text. The tokenizer retains compound terms and their component parts.
- **Reciprocal Rank Fusion (RRF) — Implemented:** Combines dense and BM25 rankings using `k = 60`, fusing up to 50 candidates from each retriever.
- **Metadata filters — Implemented:** Document and maximum-page filters are available for dense, BM25, and hybrid retrieval. Both filters were manually verified through hybrid retrieval:
  - A `paper_001` filter returned only chunks from that paper.
  - A `max_page=2` filter returned only chunks from pages 1 and 2.
- **Qdrant native sparse vectors — Planned:** Not implemented in this stage.

### Benchmark Setup

The benchmark contains 27 answerable questions. Each retrieval method returns the top 10 candidates, with no per-paper limit. Relevance is evaluated at the paper level; page labels are ignored.

Metrics:

- **Recall@5:** Fraction of target papers found in the top 5 results.
- **Precision@5:** Fraction of the top 5 chunks that belong to a target paper.
- **MRR@10:** Reciprocal rank of the first chunk belonging to a target paper.

Results are saved under `experiments/results/`.

| Question Group       |   n | Method                | Recall@5 | Precision@5 | MRR@10 |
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

Dense Recall@5 is 0.932 here, rather than the 0.96 reported in the Stage 1 per-paper-limit experiment, because this comparison has no per-paper limit and does not apply page labels.

### Observations

- On the three questions where Recall@5 differed, neither BM25 nor hybrid retrieval outperformed dense retrieval.
- For one question, RRF fusion lost a target paper that dense retrieval alone had retrieved.
- For the "thinking time" question, BM25 ranked a page-1 explanation third and hybrid ranked it fifth, while dense retrieval's top 5 missed it. This illustrates a limitation of paper-level evaluation: retrieving the correct paper does not necessarily mean retrieving the most useful passage.
- The page label for that question was removed after inspecting chunks `012` and `013`, which also answer it.

**Conclusion:** Hybrid retrieval did not demonstrate a clear overall improvement over dense retrieval on this benchmark, although it showed some advantages on semantic questions.

## Part 2 — Reranking and Diversity

**Objective:** Improve the ordering of retrieved candidates and measure the associated latency cost.

### Implemented Components

- **Retrieval pipeline:** Retrieves 30 hybrid candidates, applies cross-encoder reranking, performs deduplication, optionally applies MMR, and returns the top-k results.
- **Cross-encoder reranking:** Uses `cross-encoder/ms-marco-MiniLM-L6-v2` to score query–chunk relevance and reorder retrieved candidates.
- **Deduplication:** Drops a chunk when at least 80% of its five-word sequences are covered by a higher-ranked chunk.
- **Maximal Marginal Relevance (MMR):** Uses lambda = 0.7, reranker scores rescaled to the 0–1 range, and BGE embeddings for similarity calculations.
- **Score filtering:** A `min_score` option is available but was not used or evaluated.

### Paper-Level Benchmark

The benchmark uses the same 27 answerable questions and evaluates relevance at the paper level. NDCG@10 counts only the first chunk of each target paper.

| Method                | Recall@5 | MRR@10 | NDCG@10 | Median Latency | Candidates |
| --------------------- | -------: | -----: | ------: | -------------: | ---------: |
| Dense                 |    0.932 |  0.957 |   0.913 |          12 ms |         10 |
| Hybrid                |    0.895 |  0.968 |   0.921 |          18 ms |         10 |
| Hybrid + Rerank       |    0.920 |  1.000 |   0.943 |         285 ms |         30 |
| Hybrid + Rerank + MMR |    0.920 |  1.000 |   0.943 |         751 ms |         30 |

### Observations

- Reranking placed a target paper at rank 1 for every question, achieving an MRR@10 of 1.000. Dense retrieval retained slightly higher Recall@5.
- Reranking increased median latency from 12 ms to 285 ms, approximately 24 times the dense retrieval latency.
- MMR left all three retrieval metrics unchanged compared with reranking alone.
- MMR increased median latency from 285 ms to 751 ms. Its additional cost may come from re-embedding candidates on every query, although this has not been profiled.
- Single-query checks exposed passage-level weaknesses:
  - For the "thinking time" question, a page-1 explanation dropped out of the top 5.
  - For DPR negative sampling, `chunk_009` fell from rank 11 to rank 16, while `chunk_010` was not among the 30 candidates. Whether these chunks explicitly identify the negative types was not verified.
- The number of chunks removed by deduplication was not measured.

### Initial Decision

Keep dense retrieval as the application default, offer reranking as an optional higher-cost mode, and leave MMR disabled.

The application still uses dense retrieval for answer generation as default. Reranking is currently integrated into the app as an option for generation pipeline.

## Part 3 — Chunk-Level Evaluation

**Objective:** Measure whether retrieved passages contain useful evidence for answering a question, rather than evaluating only whether the correct paper was retrieved.

Paper-level evaluation can overestimate retrieval quality because a system may retrieve the correct document without retrieving the specific passage needed to answer the question. Chunk-level relevance labels provide a more direct evaluation of passage usefulness.

### Relevance Annotation

Ten selected questions were used for passage-level evaluation.

The initial candidate pool, containing dense, BM25, and hybrid retrieval results, consisted of 171 chunks:

- 75 relevant chunks.
- 96 non-relevant chunks.

Additional reranking and MMR results were subsequently included and labeled.

**Judging criteria:**

- **1 — Relevant:** The chunk contributes a specific fact, explanation, comparison, result, or evidence needed to answer the question.
- **0 — Not relevant:** The chunk contains only topical or incidental matches, general background, or references without providing useful evidence for the answer.

Judgments are made using the chunk text alone. Borderline cases are labeled non-relevant to favor precision over recall.

### Chunk-Level Benchmark

| Method                | Recall@5 | Precision@5 | MRR@10 | NDCG@10 |
| --------------------- | -------: | ----------: | -----: | ------: |
| Dense                 |    0.334 |       0.580 |  0.768 |   0.634 |
| BM25                  |    0.304 |       0.500 |  0.817 |   0.607 |
| Hybrid                |    0.375 |       0.640 |  0.900 |   0.678 |
| Hybrid + Rerank       |    0.427 |       0.680 |  0.811 |   0.754 |
| Hybrid + Rerank + MMR |    0.427 |       0.680 |  0.811 |   0.737 |

Best possible Recall@5 with these relevance labels is 0.682.

### Observations

- **Reranking performed best on Recall@5, Precision@5, and NDCG@10.** It achieved Recall@5 of 0.427, Precision@5 of 0.680, and NDCG@10 of 0.754.
- Hybrid retrieval achieved the highest MRR@10 of 0.900, indicating better first-relevant-result ranking on this particular evaluation.
- Reranking increased Precision@5 from 0.580 to 0.680 compared with dense retrieval: 34 relevant chunks out of 50, compared with 29 out of 50.
- MMR matched reranking on Recall@5, Precision@5, and MRR@10, but achieved a lower NDCG@10 (0.737 versus 0.754).
- Recall values for dense, BM25, and hybrid retrieval decreased compared with the initial evaluation because the expanded candidate pool contained more relevant chunks.
- The evaluation uses only 10 selected questions and one set of manually assigned relevance labels. The differences are therefore indicative rather than conclusive.

### Final Recommendation

The chunk-level evaluation provides additional evidence that reranking can improve passage retrieval quality, particularly precision and ranking quality.

Direction:

- **Dense retrieval:** Retained as the default due to its low latency and competitive paper-level recall (per-paper limit of 5).
- **Cross-encoder reranking:** Optional mode `--rerank` on the application, for comparison (answer quality and latency).
- **MMR:** Disabled for now. It did not improve the measured metrics over reranking alone and introduced substantial additional latency.

Further evaluation with a larger, independently annotated question set is needed before drawing stronger conclusions about the best retrieval configuration.

## Part 4: Generation model comparison

**Setup:** same dense retrieval, prompt and questions; temperature 0; one run each. Qwen ran with `reasoning_effort=none`.

| Measure                                               | llama3.2 | qwen3.5:4b |
| ----------------------------------------------------- | -------- | ---------- |
| Unanswerable: exact abstention sentence               | 2/6      | 6/6        |
| Unanswerable: no made-up answer (read by hand)        | 5/6      | 6/6        |
| Answerable replies containing the abstention sentence | 1/27     | 0/27       |
| Valid citations among the other answers               | 26/26    | 27/27      |
| Time, 27 answerable questions                         | 308.67 s | 354.43 s   |
| Time, 6 unanswerable questions                        | 56.96 s  | 56.00 s    |

- With qwen3.5:4b, several answers cite once at the end, not after each sentence.
- llama3.2 often refused in its own words, and still answered the Mem0 latency question as if the benchmark existed.
- Times include model and retriever loading in the script, one run each. llama3.2 was not unloaded before the Qwen run because the stop command failed, which may affect Qwen's time.
- Spot-checked Qwen errors: it expands DPR as "Dense Retrieval Embeddings", and attributes a survey to "Sandberg and Bostrom" in the Müller and Bostrom question.

**Decision :** qwen3.5:4b was made the default.
