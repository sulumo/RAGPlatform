import os
from openai import OpenAI

class LLMProvider:
    def __init__(self):  # change these variables to use a hosted API
        self.model = os.getenv("LLM_MODEL", "qwen3.5:4b")
        self.client = OpenAI(
            base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
            api_key=os.getenv("LLM_API_KEY", "ollama"))

    def generate(self, system, user):
        effort = os.getenv("LLM_REASONING_EFFORT", "none" if self.model.startswith("qwen") else "")
        extra = {"reasoning_effort": effort} if effort else {}
        response = self.client.chat.completions.create(
            model=self.model, temperature=0,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
                      **extra)
        return response.choices[0].message.content or ""