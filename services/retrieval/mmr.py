import numpy as np

def mmr(hits, vectors, top_k=5, lam=0.7):
    """hits have relevance scores; vectors are their normalized embeddings."""
    if not hits:
        return []
    scores = np.array([h.score for h in hits], dtype=float)
    spread = scores.max() - scores.min()
    relevance = (scores - scores.min()) / spread if spread else np.ones(len(hits))
    similarity = vectors @ vectors.T

    chosen, remaining = [], list(range(len(hits)))
    while remaining and len(chosen) < top_k:
        def value(i):
            redundancy = max((similarity[i, j] for j in chosen), default=0.0)
            return lam * relevance[i] - (1 - lam) * redundancy
        best = max(remaining, key=value)
        chosen.append(best)
        remaining.remove(best)
    return [hits[i] for i in chosen]