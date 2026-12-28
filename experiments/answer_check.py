import csv
from services.retrieval.dense_retriever import DenseRetriever
from services.generation.llm_provider import LLMProvider
from services.generation.answer_generator import answer
from services.generation.prompt_templates import ABSTAIN

rows = [r for r in csv.DictReader(open("experiments/questions.csv", encoding="utf-8"))
        if r["paper"]]
retriever, llm = DenseRetriever(), LLMProvider()
refused = cited = 0

for row in rows:
    text, sources = answer(row["question"], retriever, llm)
    if ABSTAIN.rstrip(".") in text:
        refused += 1
    elif sources and not any(s.startswith("WARNING") for s in sources):
        cited += 1
    print("\nQ:", row["question"], "\n" + text, *sources, sep="\n")

answered = len(rows) - refused
print(f"\nWrong or questionable refusals: {refused}/{len(rows)}")
print(f"Answers with only valid citations: {cited}/{answered}")
