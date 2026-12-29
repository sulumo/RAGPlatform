# Chunk relevance labeling guidelines

## Label definitions

- **1 (relevant):** The chunk contains information that directly answers the associated question, states a material part of the answer, or provides substantive evidence needed to construct or verify the answer.
- **0 (not relevant):** The chunk does not materially help answer the question. This includes unrelated material, keyword overlap, broad background that does not address the question, references/bibliographies, and tangential discussion.

## Decision procedure

1. Read the question and the complete available chunk text.
2. Identify the information an answer to the question would require.
3. Ask whether this chunk contributes a specific fact, explanation, mechanism, comparison, result, or evidence to that answer.
4. Assign **1** only when the contribution is substantive. Assign **0** when the connection is merely topical or incidental.
5. Judge the chunk itself, not just its source document. A chunk from the correct paper can still be irrelevant to a particular question.
6. Do not require the chunk to answer the entire question by itself. A chunk may receive **1** if it supplies a meaningful component of the answer.
7. For borderline cases, favor precision over recall: label **0** unless the chunk makes a clear, useful contribution.

## Scope and consistency notes

- The unit of judgment is one question–chunk pair. The same chunk could receive a different label if paired with a different question.
- Tables, equations, examples, and experimental results count as relevant when they provide evidence for the specific question.
- General introductions, related-work sections, and conclusions are not automatically relevant; their actual content must help answer the question.
- A chunk that only mentions a related method or uses similar terminology is not sufficient.
- Labels represent semantic usefulness for answering the supplied question, not whether the chunk is well-written, factually correct, or independently sufficient.

## Interpretation

These are human relevance judgments and therefore involve some subjectivity. The standard above prioritizes **answer-bearing evidence** over broad topical similarity. It is intended to be applied consistently across all question–chunk pairs in this evaluation set.
