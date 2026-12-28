def rrf(result_lists, k=60, top_k=5):
    scores, payloads = {}, {}
    for results in result_lists:
        for rank, hit in enumerate(results, start=1):
            key = hit.payload["chunk_id"]
            scores[key] = scores.get(key, 0) + 1 / (k + rank)
            payloads[key] = hit.payload
    best = sorted(scores, key=scores.get, reverse=True)[:top_k]
    return [(payloads[key], scores[key]) for key in best]