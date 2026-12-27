import os
from openai import OpenAI

class LLMProvider:
    def __init__(self):  # change these variables to use a hosted API
        self.model = os.getenv("LLM_MODEL", "llama3.2")
        self.client = OpenAI(
            base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
            api_key=os.getenv("LLM_API_KEY", "ollama"))

    def generate(self, system, user):
        response = self.client.chat.completions.create(
            model=self.model, temperature=0,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}])
        return response.choices[0].message.content