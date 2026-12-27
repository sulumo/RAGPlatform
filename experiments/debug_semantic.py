import inspect, sys
import numpy as np

from collections import Counter
from services.ingestion.pipeline import ingest, create_chunks
from services.ingestion.chunking import semantic_chunker as sc

params = inspect.signature(create_chunks).parameters
pct = params["semantic_percentile"].default
min_size = params["semantic_min_size"].default
print("percentile:", pct, "| min_size:", min_size)

items = list(sc.sentences(ingest(sys.argv[1]), 500))
v = sc.get_model().encode([x[0] for x in items], normalize_embeddings=True)
scores = (v[:-1] * v[1:]).sum(axis=1)
threshold = np.percentile(scores, pct)

reasons, current = Counter(), [items[0]]
for item, score in zip(items[1:], scores):
    after_heading = bool(sc.HEADING.fullmatch(current[-1][0]))
    if sc.count(sc.render(current + [item])) > 500:
        reason = "too big"
    elif not after_heading and item[3] != current[-1][3]:
        reason = "new section"
    elif not after_heading and score < threshold and sc.count(sc.render(current)) >= min_size:
        reason = "topic change"
    else:
        current.append(item)
        continue
    reasons[reason] += 1
    current = [item]

print(reasons)
print(list(dict.fromkeys(x[3] for x in items))[:30])