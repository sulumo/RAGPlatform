import csv
from services.retrieval.dense_retriever import DenseRetriever
from services.generation.llm_provider import LLMProvider
from services.generation.answer_generator import answer
from services.generation.prompt_templates import ABSTAIN

rows = [r for r in csv.DictReader(open("experiments/questions.csv", encoding="utf-8"))
        if not r["paper"]]
retriever, llm, passed = DenseRetriever(), LLMProvider(), 0

for row in rows:
    text, _ = answer(row["question"], retriever, llm)
    ok = ABSTAIN.rstrip(".") in text
    passed += ok
    print("PASS" if ok else "FAIL", "|", row["question"], "\n ", text, "\n")

print(f"Abstention: {passed}/{len(rows)}")