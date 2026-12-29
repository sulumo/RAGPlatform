# Stage 1: Baseline RAG

**Status:** Implemented; remaining issues are tracked in [Limitations and Future Work](../limitations.md).

## Part 1 — Ingestion, parsing, and chunking

**Objective:** Convert research papers into clean, traceable chunks.

### Implemented components

- **Loaders:** PyMuPDF text blocks for PDF (retaining page numbers), `python-docx` for DOCX headings and tables, and plain-text loading.
- **Cleaner:** Unicode NFKC normalization; hyphenation repair using the document's own vocabulary; removal of arXiv stamps, numeric-only blocks, and repeated headers; pattern-based heading detection.
- **Chunkers:** Fixed and sliding-window chunking; recursive splitting by paragraph, sentence, and word; semantic chunking using `all-MiniLM-L6-v2` sentence similarity with section, size, and minimum-size rules.
- **Output:** JSON document records and JSONL chunks. Token counts use `tiktoken` with `cl100k_base`.
- **Tests:** Loader, cleaner, chunker, and pipeline tests. All 22 tests passed; later reruns after fixes also passed.

### Engineering decisions

- Documents are represented at page level so chunks can retain page provenance.
- DOCX page numbers are unavailable because DOCX does not store fixed page layout.
- An early `pypdf` extraction script was a learning step and was superseded by PyMuPDF.
- Semantic chunking uses sentence similarity but also applies section and size constraints; it is not treated as an automatically superior strategy.

### Chunking experiment

**Corpus:** 10 papers.  
**Measures:** _Clean end_ is the percentage of chunks ending in `.`, `?`, `!`, or `”`. _Intact_ is the percentage of paragraphs longer than 200 characters found whole in at least one chunk. Values are means across papers.

| Strategy  | Size | Overlap | Chunks (avg.) | Avg. tokens | Clean end % | Intact % |
| --------- | ---: | ------: | ------------: | ----------: | ----------: | -------: |
| Fixed     |  300 |      0% |          94.5 |       298.7 |         6.5 |     63.4 |
| Fixed     |  300 |     10% |         105.0 |       298.4 |         6.5 |     70.6 |
| Fixed     |  300 |     20% |         117.8 |       299.0 |         6.7 |     78.7 |
| Recursive |  300 |      0% |         110.2 |       253.8 |        51.7 |     97.2 |
| Recursive |  300 |     10% |         114.0 |       254.1 |        52.5 |     97.2 |
| Recursive |  300 |     20% |         121.2 |       256.1 |        52.9 |     97.2 |
| Fixed     |  500 |      0% |          56.9 |       495.2 |         6.7 |     78.8 |
| Fixed     |  500 |     10% |          63.2 |       495.1 |         6.5 |     84.8 |
| Fixed     |  500 |     20% |          70.8 |       496.6 |         7.9 |     93.0 |
| Recursive |  500 |      0% |          63.5 |       442.5 |        46.4 |     99.5 |
| Recursive |  500 |     10% |          65.9 |       447.0 |        48.9 |     99.5 |
| Recursive |  500 |     20% |          72.4 |       445.5 |        46.1 |     99.5 |
| Fixed     |  800 |      0% |          35.7 |       790.6 |         7.6 |     86.8 |
| Fixed     |  800 |     10% |          39.6 |       789.6 |         6.0 |     95.0 |
| Fixed     |  800 |     20% |          44.3 |       792.5 |         6.2 |     97.2 |
| Recursive |  800 |      0% |          38.2 |       739.8 |        50.1 |     99.9 |
| Recursive |  800 |     10% |          40.5 |       736.3 |        45.3 |     99.9 |
| Recursive |  800 |     20% |          44.3 |       740.0 |        44.7 |     99.9 |
| Semantic  |  300 |       — |         148.2 |       190.4 |        74.7 |     74.4 |
| Semantic  |  500 |       — |         124.7 |       227.3 |        75.0 |     83.2 |
| Semantic  |  800 |       — |         115.3 |       248.8 |        76.0 |     85.8 |

**Semantic tuning:** Initial runs averaged about 110 tokens at every maximum-size setting. Split-reason counts indicated that topic changes dominated. Changing the percentile threshold from 20 to 10 and the minimum size from 100 to 200 roughly doubled average chunk size.

**Conclusions:** Overlap mainly benefits fixed-size chunking. Recursive chunking best preserved long paragraphs in these experiments. Semantic chunks had cleaner endings but preserved fewer long paragraphs intact. These are text-boundary proxies, not retrieval-quality measurements.

## Part 2 — Dense retrieval and answer generation

**Objective:** Build a working question-answering pipeline with source citations.

### Implemented components

- **Embeddings:** `BAAI/bge-small-en-v1.5`, 384 dimensions, normalized embeddings, and the model's query instruction. Title and section are prepended to chunk text for embedding only.
- **Vector store:** Qdrant local mode with cosine distance. Qdrant scores matched an earlier NumPy search.
- **Generation:** `llama3.2` through Ollama's OpenAI-compatible API, with temperature 0. Provider URL and key are configured through environment variables.
- **Citations:** Source titles and pages are taken from chunk metadata. Paper-reference numbers are stripped from the prompt; missing or nonexistent citation numbers raise warnings.
- **Interface:** CLI question loop in `app.py`.

### Decisions and configuration

- **Chunk size changed from 500 to 350 tokens:** 150 of 659 chunks exceeded the embedding model's 512-token input limit at 500 tokens. With 350-token chunks and 35-token overlap, none of 2,222 chunks exceeded it.
- Added title overrides for five papers without usable PDF titles: `paper_001`, `paper_002`, `paper_003`, `paper_009`, and `paper_010`.
- Tightened the heading pattern after a proof line was incorrectly detected as a section heading.
- Applied a bibliography filter based on a `References` section containing at least five years: 2,222 chunks became 2,006, with no change in the reported retrieval hit or recall.
- Did not apply a score threshold because answerable and unanswerable top-score ranges overlapped: the minimum answerable score was 0.698 and the maximum unanswerable score was 0.849.

## Part 3 — Dense retrieval evaluation

**Setup:** 33 questions (27 answerable and 6 unanswerable), using 350/35 chunks. `hit@k` requires all target papers to appear in the top k; questions with more target papers than k are skipped. At this stage, three questions had page labels; a retrieved chunk passed the page rule if it started on the labeled page or the preceding page.

### Embedding-model comparison

No per-paper limit; before bibliography filtering.

| Model                   | hit@1 | hit@3 | hit@5 | hit@10 |
| ----------------------- | ----: | ----: | ----: | -----: |
| `bge-small-en-v1.5`     |  0.87 |  0.81 |  0.81 |   0.85 |
| `multilingual-e5-small` |  0.78 |  0.81 |  0.81 |   0.85 |

`hit@1` covers 23 single-paper questions; the other k values cover 27 questions.

### Per-paper result limit

BGE embeddings; before bibliography filtering.

| Per-paper limit | hit@1 | hit@3 | hit@5 | hit@10 |
| --------------- | ----: | ----: | ----: | -----: |
| None            |  0.87 |  0.81 |  0.81 |   0.85 |
| 3               |  0.87 |  0.81 |  0.89 |   0.96 |
| 2               |  0.87 |  0.89 |  0.96 |   0.96 |

With a limit of 2, recall@1/3/5/10 was 0.81/0.93/0.96/0.96. Multi-paper misses were often caused by one paper occupying too many result slots.

### Chunk-size comparison

Per-paper limit 2; bibliography filtered.

| Size / overlap | Chunks | hit@1 | hit@5 | recall@5 |
| -------------- | -----: | ----: | ----: | -------: |
| 350 / 35       |  2,006 |  0.87 |  0.96 |     0.96 |
| 250 / 25       |  3,049 |  0.83 |  0.96 |     0.96 |

**Decision:** Retain 350/35. The difference was one question at hit@1, while the larger chunks produced a smaller index.

**Later configuration change:** The dense retriever's default per-paper limit was raised from 2 to 5 for the Stage 2 comparison. With a top-5 result set, this imposes no effective per-paper restriction.

## Part 4 — Generation evaluation

| Measure                                        | Earlier prompt | Current prompt |
| ---------------------------------------------- | -------------: | -------------: |
| Unanswerable questions refused                 |            6/6 |            6/6 |
| Answerable questions refused                   |           2/27 |           2/27 |
| Answers containing only valid citation numbers |          22/25 |          24/25 |

The prompt was revised after an answer copied an example sentence. The example was removed, and instructions about relevance and not conflating systems were added.

**Support check:** For three answers generated with the earlier prompt and checked against cited chunks, four claims were supported, none partly supported, and three unsupported. The unsupported claims described A-Mem rather than Mem0.

A name-to-paper alias filter for DPR and Mem0 was considered and declined because it would fit the system to the current papers and questions.

**Conclusion:** Abstention and citation-number validity are encouraging checks, but neither establishes factual correctness or claim-level source support.

---
