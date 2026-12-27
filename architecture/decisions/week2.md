# Research Paper RAG

A command-line assistant that answers questions about AI research papers and cites its sources.

## Pipeline

1. **Indexing:** load (PDF, DOCX, TXT) → clean → chunk → embed → store in Qdrant
2. **Querying:** embed question → retrieve → build prompt → generate → check citations

| Setting         | Value                                     |
| --------------- | ----------------------------------------- |
| Chunking        | Recursive, 350 tokens, 35 overlap         |
| Embedding model | `BAAI/bge-small-en-v1.5` (384 dimensions) |
| Vector store    | Qdrant, local mode, cosine distance       |
| Retrieval       | Top 5, at most 2 chunks per paper         |
| LLM             | `llama3.2` through Ollama                 |
| Corpus          | 2,222 chunks from the papers in `papers/` |

## Run

```bash
python3 -m services.ingestion.pipeline papers/paper_001.pdf \
  --strategy recursive --size 350 --overlap 35 --output-dir processed/week2
python3 -m services.retrieval.dense_retriever index
python3 app.py
python3 -m experiments.evaluate
python3 -m pytest tests -v
```

Run the first command once for each paper. Re-index after changing chunks or the embedding model.

## Retrieval results

33 questions: 27 answerable, 6 unanswerable.

| BGE setting        | hit@3 | hit@5 | hit@10 |
| ------------------ | ----- | ----- | ------ |
| No per-paper limit | 0.81  | 0.81  | 0.85   |
| Limit 3            | 0.81  | 0.89  | 0.96   |
| Limit 2            | 0.89  | 0.96  | 0.96   |

- hit@1 is 0.87 over the 23 single-paper questions.
- E5-small without a limit matched BGE at hit@3, hit@5 and hit@10, with lower hit@1 (0.78).
- Top scores overlap (answerable minimum 0.698, unanswerable maximum 0.849), so no score threshold is used.

**Caveats:** most questions are judged by paper, not by passage. The per-paper limit was tuned on the same questions used to report it.

## Generation (spot checks only)

- The refusals seen for unanswerable questions were correct. The full set of 6 has not been scored.
- Citations are unreliable: some answers have none, and earlier ones cited nonexistent sources.
- Answer correctness has not been checked systematically against the papers.

## Chunking results (10 papers, 500 tokens)

| Strategy               | Clean endings | Intact long paragraphs |
| ---------------------- | ------------- | ---------------------- |
| Fixed, 10% overlap     | 6.5%          | 84.8%                  |
| Recursive, 10% overlap | 48.9%         | 99.5%                  |
| Semantic               | 75.0%         | 83.2%                  |

## Known limitations

- Figure labels, footnotes and tables can break up text.
- Heading detection can mislabel or miss sections.
- Cited page numbers show where a chunk starts.
- DOCX files have no page numbers.

## Next steps

- Score all unanswerable questions and check answers by hand.
- Compare a second chunk size in retrieval.
- Add page labels to the evaluation questions.
- Try a larger LLM.
