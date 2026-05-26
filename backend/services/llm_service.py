import logging
import time
from typing import Optional, List
from services.groq_provider import GroqProvider, RateLimitError
from services.openrouter_provider import OpenRouterProvider
from services.openai_provider import OpenAIProvider
from services.gemini_provider import GeminiProvider

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self):
        self.providers = []
        self._init_providers()

    def _init_providers(self):
        providers = [
            GroqProvider(),
            OpenRouterProvider(),
            GeminiProvider(),
            OpenAIProvider(),
        ]
        self.providers = [p for p in providers if p.is_available]
        if self.providers:
            names = [p.name for p in self.providers]
            logger.info(f"LLM providers available: {names}")
        else:
            logger.warning("No LLM providers configured. AI features will be unavailable.")

    def get_available_providers(self) -> List[dict]:
        all_providers = [
            {"name": "groq", "is_active": False, "model": None},
            {"name": "openrouter", "is_active": False, "model": None},
            {"name": "openai", "is_active": False, "model": None},
            {"name": "gemini", "is_active": False, "model": None},
        ]
        for provider_info in all_providers:
            for p in self.providers:
                if p.name == provider_info["name"]:
                    provider_info["is_active"] = True
                    provider_info["model"] = p.model
                    break
        return all_providers

    def call_llm(self, system_prompt: str, user_content: str, preferred_provider: str = "auto") -> str:
        if not self.providers:
            raise Exception("No LLM providers are configured. Please add at least one API key in Settings.")

        ordered = self._get_ordered_providers(preferred_provider)

        last_error = None
        for provider in ordered:
            try:
                logger.info(f"Trying provider: {provider.name}")
                result = provider.call(system_prompt, user_content)
                return result
            except RateLimitError:
                logger.warning(f"Provider {provider.name} rate limited, trying next...")
                time.sleep(1)
                try:
                    result = provider.call(system_prompt, user_content)
                    return result
                except Exception as retry_err:
                    last_error = retry_err
                    logger.warning(f"Retry for {provider.name} also failed: {retry_err}")
                    continue
            except Exception as e:
                last_error = e
                logger.error(f"Provider {provider.name} failed: {e}")
                continue

        raise Exception(f"All LLM providers failed. Last error: {last_error}")

    def _get_ordered_providers(self, preferred: str):
        if preferred == "auto" or not preferred:
            return self.providers

        preferred_list = []
        others = []
        for p in self.providers:
            if p.name == preferred:
                preferred_list.append(p)
            else:
                others.append(p)
        return preferred_list + others

    def add_provider(self, provider_name: str, api_key: str, model: str = None):
        self.providers = [p for p in self.providers if p.name != provider_name]

        provider_map = {
            "groq": lambda: GroqProvider(api_key=api_key, model=model),
            "openrouter": lambda: OpenRouterProvider(api_key=api_key, model=model),
            "openai": lambda: OpenAIProvider(api_key=api_key, model=model),
            "gemini": lambda: GeminiProvider(api_key=api_key, model=model),
        }
        factory = provider_map.get(provider_name)
        if factory:
            new_provider = factory()
            if new_provider.is_available:
                self.providers.append(new_provider)

    def remove_provider(self, provider_name: str):
        self.providers = [p for p in self.providers if p.name != provider_name]


llm_service = LLMService()
