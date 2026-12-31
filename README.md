# Research Paper RAG

A retrieval-augmented question-answering system over AI research papers. The project builds a RAG pipeline from basic components and evaluates how ingestion, chunking, retrieval, and prompting choices affect results. Answers are grounded in retrieved paper text, include paper/page citations, and are prompted to abstain when evidence is insufficient.

## Architecture

```mermaid
flowchart LR
    A[PDF / DOCX / TXT] --> B[Parse and clean] --> C[Chunk] --> D[Embed] --> E[(Qdrant)]
    C --> F[BM25 index]

    Q[Question] --> G[Dense retrieval]
    Q --> H[BM25 retrieval]
    E --> G
    F --> H
    G --> I{Retrieval path}
    H --> I
    I --> J[Dense or RRF-fused results]
    J --> K[Optional reranking / MMR]
    K --> L[LLM answer with citations]
```

The command-line application currently uses **dense retrieval** for answer generation. BM25 and hybrid retrieval with Reciprocal Rank Fusion (RRF) are implemented and evaluated, but are not yet connected to the generation path. Cross-encoder reranking and Maximal Marginal Relevance (MMR) are also implemented and benchmarked as retrieval enhancements, but are not currently used by the application.

## Current Capabilities

- Ingest PDF, DOCX, and TXT research papers, retaining page and section metadata where available.
- Clean extracted text and create fixed-size, recursive, or semantic chunks.
- Generate dense embeddings and index them in local Qdrant.
- Retrieve with dense search, BM25, or hybrid RRF; apply document and page metadata filters.
- Apply cross-encoder reranking, deduplication, and MMR to improve retrieval quality and result diversity.
- Generate answers with source/page citations, citation-number checks, and abstention instructions.
- Run scripted chunking, retrieval, and generation evaluations.

## Technology

Python · PyMuPDF · python-docx · tiktoken · Sentence Transformers · `BAAI/bge-small-en-v1.5` · Qdrant · `rank-bm25` · Ollama (`llama3.2`,`qwen3.5:4b`) · pytest

## Evaluation Highlights

The working benchmark contains **33 questions**: 27 answerable and 6 unanswerable. Retrieval metrics below are paper-level, not passage-level. The Stage 2 comparison used the same 27 answerable questions, top 10 candidates, and no per-paper limit.

### Retrieval Strategy Comparison

| Retrieval Method | Recall@5 | Precision@5 | MRR@10 |
| ---------------- | -------: | ----------: | -----: |
| Dense            |    0.932 |       0.933 |  0.957 |
| BM25             |    0.846 |       0.844 |  0.904 |
| Hybrid (RRF)     |    0.895 |       0.941 |  0.968 |

- Hybrid retrieval did not show a clear overall improvement over dense retrieval on this benchmark.

### Reranking Evaluation

- On the paper-level benchmark, cross-encoder reranking increased MRR@10 from **0.957 to 1.000**, while Recall@5 decreased slightly from 0.932 to 0.920.
- Median retrieval latency increased from **12 ms to 285 ms** with reranking.
- On a separate set of 10 hand-labeled questions, reranking improved Precision@5 from **0.600 to 0.700** and NDCG@10 from **0.645 to 0.772**.

These results suggest that reranking can improve the ordering and relevance of retrieved passages, but introduces additional latency and does not necessarily improve recall.

### Chunking and Generation

- In a 10-paper chunking comparison, recursive chunking preserved **99.5%** of paragraphs longer than 200 characters intact, versus **84.8%** for fixed-size chunking (500 tokens, 10% overlap).
- With `qwen3.5:4b`, all 6 unanswerable questions were refused and all 27 answerable ones had valid citation numbers, at about 15% more time than `llama3.2`. For detailed comparison, see [stage02_advanced_retrieval.md](docs/stages/stage02_advanced_retrieval.md)
- `qwen3.5:4b` is now the default LLM for answer generation.
- Valid citation numbers do not establish that the cited passages support the answer. Wrong-system answers remain an observed failure.

These results are preliminary: the question set is small, relevance is mostly judged at paper level, and some retrieval settings were selected after inspecting benchmark results. The reranking evaluation also uses a separate, smaller hand-labeled question set. See the limitations document before interpreting the scores.

## Run

Install the Python dependencies and ensure Ollama is running with the model available:

```bash
pip install pymupdf python-docx tiktoken sentence-transformers numpy qdrant-client openai rank-bm25 pytest
ollama pull qwen3.5:4b
```

Ingest the PDF papers, build the dense index, and start the CLI:

```bash
for f in papers/*.pdf; do
    python3 -m services.ingestion.pipeline "$f" --strategy recursive --size 350 --overlap 35 --output-dir processed/chunks_s350
done

python3 -m services.retrieval.dense_retriever index
python3 app.py
```

Run tests and evaluation scripts:

```bash
python3 -m pytest tests -v
python3 -m experiments.evaluate
python3 -m experiments.abstention
python3 -m experiments.answer_check
```

## Documentation

- [Development log](docs/dev_log.md): stage-by-stage implementation, decisions, experiments, and evaluation results.
- [Limitations and future work](docs/limitations.md): observed failures, evaluation caveats, and planned improvements.
