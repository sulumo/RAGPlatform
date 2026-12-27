from services.retrieval.dense_retriever import DenseRetriever
from services.generation.llm_provider import LLMProvider
from services.generation.answer_generator import answer

retriever, llm = DenseRetriever(), LLMProvider()
while question := input("\nQuestion (Enter to quit): ").strip():
    text, sources = answer(question, retriever, llm)
    print(text, *sources, sep="\n")