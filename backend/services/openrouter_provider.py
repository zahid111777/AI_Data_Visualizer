import requests
import os
import time
import logging
from services.groq_provider import RateLimitError

logger = logging.getLogger(__name__)


class OpenRouterProvider:
    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.model = model or os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3-70b-instruct:free")
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.name = "openrouter"

    @property
    def is_available(self) -> bool:
        return bool(self.api_key)

    def call(self, system_prompt: str, user_content: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:3000",
            "X-Title": "AI Data Visualizer",
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.3,
            "max_tokens": 4096,
        }
        start = time.time()
        response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
        latency = time.time() - start

        if response.status_code == 429:
            logger.warning(f"OpenRouter rate limited. Latency: {latency:.2f}s")
            raise RateLimitError("OpenRouter rate limited")

        response.raise_for_status()
        data = response.json()
        result = data["choices"][0]["message"]["content"]
        logger.info(f"OpenRouter call successful. Model: {self.model}, Latency: {latency:.2f}s")
        return result
