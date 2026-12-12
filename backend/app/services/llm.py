"""Gemini-backed language model provider behind a small interface."""

from abc import ABC, abstractmethod
import json

from google import genai

from backend.config import SETTINGS


class LLMProvider(ABC):
    @abstractmethod
    def analyze(self, prompt: str) -> dict:
        """Analyze prompt and return parsed JSON."""


class GeminiProvider(LLMProvider):
    def __init__(
        self, api_key: str = "", model: str = "", client=None
    ) -> None:
        self.api_key = api_key or SETTINGS.gemini_api_key
        self.model = model or SETTINGS.gemini_model
        self.client = client or (
            genai.Client(api_key=self.api_key) if self.api_key else None
        )

    def analyze(self, prompt: str) -> dict:
        if self.client is None:
            return {}
        try:
            interaction = self.client.interactions.create(
                model=self.model,
                input=prompt,
                response_format={"type": "text", "mime_type": "application/json"},
                store=False,
            )
            return json.loads(interaction.output_text or "")
        except Exception as exc:
            message = str(exc).replace(self.api_key, "[REDACTED]")
            raise RuntimeError(f"Gemini analysis failed: {message}") from exc
