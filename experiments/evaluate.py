import csv, sys
import numpy as np
from dotenv import load_dotenv
from services.embeddings.embedding_model import EmbeddingModel
from services.embeddings.embedding_service import load_chunks, embedding_text

load_dotenv()

name = sys.argv[1] if len(sys.argv) > 1 else "BAAI/bge-small-en-v1.5"
rows = list(csv.DictReader(open("experiments/questions.csv", encoding="utf-8")))
print("Questions:", len(rows), "| answerable:", sum(bool(r["paper"]) for r in rows))

chunks, model = load_chunks(), EmbeddingModel(name)
vectors = model.embed_passages([embedding_text(c) for c in chunks])
hits = {1: [], 3: [], 5: [], 10: []}
top_scores = {True: [], False: []}


def covered(row, top):
    """True if every target paper appears (on the right page, if one is given)."""
    def match(chunk, paper):
        if chunk["document_id"] != paper:
            return False
        return not row["page"] or int(row["page"]) - chunk["metadata"]["page"] in (0, 1)

    return all(any(match(chunks[i], p) for i in top) for p in row["paper"].split(";"))


recalls = {k: [] for k in hits}

def recall(row, top):
    """Fraction of the target papers found."""
    papers = row["paper"].split(";")
    return np.mean([covered({**row, "paper": p}, top) for p in papers])


def diversify(order, max_per_paper):
    used, keep = {}, []
    for i in order:
        paper = chunks[i]["document_id"]
        if used.get(paper, 0) < max_per_paper:
            used[paper] = used.get(paper, 0) + 1
            keep.append(i)
        if len(keep) == 10:
            break
    return keep

for row in rows:
    scores = vectors @ model.embed_query(row["question"])
    top = diversify(np.argsort(-scores), 2)
    answerable = bool(row["paper"])
    top_scores[answerable].append(scores[top[0]])
    if not answerable:
        continue
    for k in hits:
        if k >= len(row["paper"].split(";")):  # k chunks cannot cover more than k papers
            hits[k].append(covered(row, top[:k]))
    for k in recalls:
        recalls[k].append(recall(row, top[:k]))
    needed = len(row["paper"].split(";"))
    missed = [k for k in hits if k >= needed and not covered(row, top[:k])]
    if missed:
        print("MISS at k =", missed, "|", row["question"], "| got:",
            [(chunks[i]["document_id"], chunks[i]["metadata"]["page"])
               for i in top[:max(missed)]])

for k, values in hits.items():
    print(f"hit@{k}: {np.mean(values):.2f} ({len(values)} questions)")
for k, values in recalls.items():
    print(f"recall@{k}: {np.mean(values):.2f} ({len(values)} questions)")
yes, no = np.array(top_scores[True]), np.array(top_scores[False])
print(f"top score, answerable:   min {yes.min():.3f} median {np.median(yes):.3f}")
print(f"top score, unanswerable: median {np.median(no):.3f} max {no.max():.3f}")