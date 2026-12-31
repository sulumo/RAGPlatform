SYSTEM = """Rewrite the question as one clear, standalone search query for AI research papers.
Use the conversation history only to resolve words like "it" or "that method".
Keep all names and numbers. Do not answer the question. Return only the query."""

def rewrite(question, llm, history=()):
    user = "History:\n" + "\n".join(history) + f"\n\nQuestion: {question}"
    return llm.generate(SYSTEM, user).strip().strip('"') or question