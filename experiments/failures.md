# Failure log

## Extraction and chunking

| Problem                                         | Example                                    | Possible fix                        |
| ----------------------------------------------- | ------------------------------------------ | ----------------------------------- |
| Figure labels and footnotes interrupt sentences | paper_006, p.1                             | Try a layout-aware parser (Docling) |
| Text above figures becomes many tiny blocks     | Chunks full of blank lines                 | Same                                |
| Accents and math symbols extract wrongly        | "Oğuz"; Σ and Π in RAG formulas            | Compare other parsers               |
| False headings                                  | A proof line; "500 GPQA Diamond" table row | Use font or layout information      |
| Missed headings                                 | Lettered appendix labeled "References"     | Same                                |
| No page numbers for DOCX                        | All DOCX files                             | Convert to PDF                      |
| Semantic chunks are small                       | paper level averages well under the limit  | Tune thresholds                     |

## Retrieval

| Question                             | Problem                                                                |
| ------------------------------------ | ---------------------------------------------------------------------- |
| Making a model think longer          | Page 1 explanation not in top 10. A wording gap is the suspected cause |
| Scoring intermediate reasoning steps | Expected paper not ranked first                                        |
| Harness comparison, Agentic RAG      | Not all target papers in top 3 (all found in top 5)                    |

Possible later experiments: hybrid search, query rewriting, reranking.

## Generation

| Question                                  | Problem                                                       | Seen with                            |
| ----------------------------------------- | ------------------------------------------------------------- | ------------------------------------ |
| DPR negative sampling                     | Describes Lychee-Reranker's method, with a valid citation     | Both prompts                         |
| Mem0 memory                               | Describes A-Mem, a related system mentioned in the Mem0 paper | Both prompts                         |
| Self-governing agents                     | Repeated the prompt's example sentence                        | First prompt (example since removed) |
| Visual question answering                 | Gave DPR's definition of open-domain QA                       | First prompt                         |
| Multi-agent failures, ToolRL, Agentic RAG | No citations                                                  | First prompt                         |

Lesson: citation checks confirm that a source number exists, not that the source supports the claim.
