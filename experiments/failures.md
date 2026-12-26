## Conclusion

Baseline: recursive chunking, 500 tokens, 10% overlap (10 papers).

- 99.5% of longer paragraphs stayed intact.
- 48.9% of chunks ended with sentence punctuation.
- Semantic (500) had cleaner endings (75%) but kept fewer paragraphs (83%).
- Retrieval quality is not yet tested.

## Known limitations

- Figure labels and footnotes can interrupt sentences.
- Some accented characters extract wrongly (e.g. "Oğuz").
- DOCX files have no page numbers.
- Heading detection misses some unnumbered headings.
- Simple sentence splitting can break at "et al." and "e.g.".
