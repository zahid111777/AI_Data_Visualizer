import requests
import os
import time
import logging
from services.groq_provider import RateLimitError

logger = logging.getLogger(__name__)


class GeminiProvider:
    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.name = "gemini"

    @property
    def is_available(self) -> bool:
        return bool(self.api_key)

    def _build_url(self) -> str:
        return f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"

    def call(self, system_prompt: str, user_content: str) -> str:
        url = self._build_url()
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": f"{system_prompt}\n\n{user_content}"}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 4096,
            },
        }
        start = time.time()
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        latency = time.time() - start

        if response.status_code == 429:
            logger.warning(f"Gemini rate limited. Latency: {latency:.2f}s")
            raise RateLimitError("Gemini rate limited")

        response.raise_for_status()
        data = response.json()
        result = data["candidates"][0]["content"]["parts"][0]["text"]
        logger.info(f"Gemini call successful. Model: {self.model}, Latency: {latency:.2f}s")
        return result
