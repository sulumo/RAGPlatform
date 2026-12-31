SYSTEM = """Classify the question. Reply with one word only.
COMPLEX: it compares several things or asks several separate questions.
SIMPLE: everything else."""

def route(question, llm):
    return "decompose" if "COMPLEX" in llm.generate(SYSTEM, question).upper() else "direct"