def shingles(text, n=5):
    words = text.lower().split()
    return {tuple(words[i:i + n]) for i in range(max(1, len(words) - n + 1))}

def deduplicate(hits, threshold=0.8):
    kept, seen = [], []
    for hit in hits:  # best first, so the higher-ranked copy survives
        current = shingles(hit.payload["text"])
        if any(len(current & s) / min(len(current), len(s)) >= threshold for s in seen):
            continue
        kept.append(hit)
        seen.append(current)
    return kept