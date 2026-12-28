# Research Paper RAG

A command-line assistant that answers questions about AI research papers and cites its sources.

## Pipeline

1. **Indexing:** load (PDF, DOCX, TXT) → clean → chunk → embed → store in Qdrant
2. **Querying:** embed question → retrieve → build prompt → generate → check citation numbers

| Setting         | Value                                                                  |
| --------------- | ---------------------------------------------------------------------- |
| Corpus          | 25 papers, 2,006 indexed chunks (216 bibliography chunks filtered out) |
| Chunking        | Recursive, 350 tokens, 35 overlap                                      |
| Embedding model | `BAAI/bge-small-en-v1.5` (384 dimensions)                              |
| Vector store    | Qdrant, local mode, cosine distance                                    |
| Retrieval       | Top 5, at most 2 chunks per paper                                      |
| LLM             | `llama3.2` through Ollama                                              |

## Run

```bash
for f in papers/*.pdf; do
  python3 -m services.ingestion.pipeline "$f" --strategy recursive --size 350 --overlap 35 --output-dir processed/week2
done
python3 -m services.retrieval.dense_retriever index
python3 app.py
```

```bash
python3 -m pytest tests -v
python3 -m experiments.evaluate
python3 -m experiments.abstention
python3 -m experiments.answer_check
```

## Retrieval evaluation

33 questions: 27 answerable, 6 unanswerable.

- **hit@k:** share of questions where all target papers are in the top k (questions with more than k targets are skipped).
- **recall@k:** average fraction of target papers found in the top k.
- **Page rule:** where a page is labeled, the chunk must start on that page or the one before.

| k   | hit@k               | recall@k |
| --- | ------------------- | -------- |
| 1   | 0.87 (23 questions) | 0.81     |
| 3   | 0.89 (27)           | 0.93     |
| 5   | 0.96 (27)           | 0.96     |
| 10  | 0.96 (27)           | 0.96     |

### Experiments

- **Per-paper limit** (before reference filtering), hit@5: none 0.81, three 0.89, two 0.96.
- **Embedding models** (no limit): BGE and E5-small tied on hit@3, @5 and @10. hit@1 was 0.87 vs 0.78.
- **Chunk size:** 250/25 (3,049 chunks) matched 350/35 except hit@1 (0.83 vs 0.87, one question).
- **Reference filtering:** 2,222 → 2,006 chunks, with no change in hit or recall.
- **Score threshold:** not used. Top scores overlap (answerable minimum 0.698, unanswerable maximum 0.849).

## Generation evaluation

| Measure                | First prompt | Revised prompt |
| ---------------------- | ------------ | -------------- |
| Unanswerable refused   | 6/6          | 6/6            |
| Answerable refused     | 2/27         | 2/27           |
| Valid citation numbers | 22/25        | 24/25          |

A valid citation number does not mean the answer is correct. See `failures.md`.

Support check (first prompt, 3 answers): 4 claims supported, 0 partly, 3 unsupported.

## Chunking comparison (10 papers, 500 tokens)

| Strategy               | Clean endings | Intact long paragraphs |
| ---------------------- | ------------- | ---------------------- |
| Fixed, 10% overlap     | 6.5%          | 84.8%                  |
| Recursive, 10% overlap | 48.9%         | 99.5%                  |
| Semantic               | 75.0%         | 83.2%                  |

## Limitations of this evaluation

- Retrieval is mostly judged by paper, not by passage.
- Retrieval settings were tuned on the same questions used to report them.
- Answer correctness has only been spot-checked.
