"""Label pooled chunks in the terminal. Progress is saved after every answer."""
import csv

PATH = "experiments/chunk_labels.csv"
with open(PATH, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))


def save():
    with open(PATH, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


todo = [r for r in rows if r["relevant"].strip() not in ("0", "1")]
for n, row in enumerate(todo, 1):
    print("\n" + "=" * 70)
    print(f"{n}/{len(todo)} | {row['chunk_id']} | page {row['page']}")
    print(f"QUESTION: {row['question']}\n\n{row['text']}\n")
    answer = ""
    while answer not in ("1", "0", "s", "q"):
        answer = input("Relevant? 1 = yes, 0 = no, s = skip, q = quit: ").strip().lower()
    if answer == "q":
        break
    if answer != "s":
        row["relevant"] = answer
        save()

left = sum(r["relevant"].strip() not in ("0", "1") for r in rows)
print(f"{left} rows still unlabeled.")