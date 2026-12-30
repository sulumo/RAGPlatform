# Limitations and Future Work

This document records observed failures, weaknesses in the current evaluation, suspected limitations that have not yet been verified, and proposed improvements. An item marked _suspected_ should not be treated as an established cause.

## Observed failures

### Generation

| Case                      | Failure                                                             | Status                                |
| ------------------------- | ------------------------------------------------------------------- | ------------------------------------- |
| DPR negative sampling     | Describes Lychee-Reranker's method while providing a valid citation | Open                                  |
| Mem0 memory               | Describes A-Mem, a related system discussed in the Mem0 paper       | Open                                  |
| Self-governing agents     | Copied the prompt's example sentence                                | Example removed; answer not rechecked |
| Visual question answering | Returned DPR's definition of open-domain QA                         | Not rechecked                         |
| Some answers              | One of 25 answers with the current prompt had no citations          | Open                                  |

### Retrieval

| Case                         | Failure                                                                              | Status                                                                                          |
| ---------------------------- | ------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------- |
| "Thinking time" question     | Dense retrieval ranks reference and loosely related chunks above direct explanations | Open                                                                                            |
| Intermediate reasoning steps | BM25 and hybrid miss the target paper in the top 5                                   | Open                                                                                            |
| Multi-paper questions        | One paper can occupy most result slots                                               | Partial: a per-paper limit of 2 helped in an earlier experiment, but is not the current default |
| Bibliography filtering       | A reference chunk still appeared in dense retrieval results after filtering          | Open                                                                                            |

### Extraction and chunking

| Problem                                              | Status                                                                   |
| ---------------------------------------------------- | ------------------------------------------------------------------------ |
| Figure labels and footnotes interrupt sentences      | Open                                                                     |
| Text near figures becomes many tiny blocks           | Open                                                                     |
| Accents and mathematical symbols extract incorrectly | Open                                                                     |
| Table rows or proof lines are detected as headings   | Partial: heading pattern was tightened; table-row case remains           |
| Lettered appendices are missed as headings           | Open                                                                     |
| DOCX documents have no page numbers                  | Accepted limitation: DOCX does not store pagination as fixed page layout |

## Evaluation limitations

The current results should be interpreted in light of the following methodological weaknesses:

- The benchmark has 33 questions (27 answerable and 6 unanswerable). With 27 answerable questions, one question changes a proportion by approximately 0.04; the numeric question group contains only two questions.
- Relevance is mostly judged at the paper level. A relevant paper can therefore receive credit even when the retrieved passage does not answer the question.
- The per-paper retrieval limit and one page label were changed after inspecting results; there is no held-out evaluation set.
- Question types were assigned by one labeler, after some retrieval results had already been inspected.
- Chunking experiments use proxy measures (clean endings and intact long paragraphs), not downstream retrieval or answer quality. They also used an earlier version of the heading rules.
- The embedding-model comparison predates bibliography filtering.
- Citation checks establish that a citation number exists, not that the cited passage supports the associated claim.
- The answer-support check covers only three answers and used the earlier prompt.
- BM25, fusion, and metadata filters have no reported unit-test coverage.

## Suspected limitations

- A wording mismatch may explain the "thinking time" retrieval miss.
- `llama3.2` may be too small to distinguish closely related systems consistently.
- Equal weighting in RRF may allow weaker BM25 rankings to outweigh strong dense rankings in some cases.
- Token counts from `cl100k_base` only approximate the embedding model's tokenizer.
- Hard-coded title overrides will not generalize automatically to a different corpus.

## Proposed improvements

| Improvement                               | Addresses                                             | Status                                                 |
| ----------------------------------------- | ----------------------------------------------------- | ------------------------------------------------------ |
| Add chunk-level relevance labels          | Paper-level scoring can hide passage-level misses     | Partial: 10 questions, one set of labels               |
| Create held-out questions                 | Tuning and reporting on the same benchmark            | Planned                                                |
| Add more numeric and exact-term questions | Small and imbalanced question categories              | Planned                                                |
| Run a broader claim-support evaluation    | Answer correctness is not yet measured systematically | Planned                                                |
| Compare a larger LLM                      | Wrong-system answers                                  | Done; Qwen often omits citations                       |
| Add and evaluate reranking                | Passage ordering and retrieval relevance              | Implemented; optional --rerank in the app              |
| Test query rewriting                      | Possible wording mismatch                             | Planned                                                |
| Evaluate weighted fusion                  | Equal weighting in RRF                                | Idea                                                   |
| Evaluate Qdrant native sparse vectors     | Current in-memory BM25 implementation                 | Planned                                                |
| Test layout-aware parsing (e.g. Docling)  | Figure, table, and heading extraction problems        | Planned                                                |
| Add a named-system alias filter           | Wrong-paper answers                                   | Declined: risks fitting the current paper/question set |

## Interpretation

The current system demonstrates a working ingestion-to-answer pipeline and useful retrieval baselines. It does **not** yet establish reliable passage-level retrieval or factual answer correctness. The next evaluation work should prioritize passage-level labels, a held-out question set, and systematic claim-to-source support checks before drawing strong conclusions about advanced retrieval methods.
