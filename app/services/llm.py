"""Gemini-backed language model provider behind a small interface."""

from abc import ABC, abstractmethod
import json

from config import SETTINGS


class LLMProvider(ABC):
    @abstractmethod
    def analyze(self, prompt: str) -> dict:
        """Analyze prompt and return parsed JSON."""


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str = "", model: str = "") -> None:
        self.api_key = api_key or SETTINGS.gemini_api_key
        self.model = model or SETTINGS.gemini_model

    def analyze(self, prompt: str) -> dict:
        if not self.api_key:
            return {}
        try:
            import google.generativeai as genai

            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model)
            response = model.generate_content(prompt)
            text = response.text.strip()
            if text.startswith("```"):
                text = text.split("```", 2)[1]
                if text.startswith("json"):
                    text = text[4:]
            return json.loads(text)
        except Exception as exc:
            raise RuntimeError(f"Gemini analysis failed: {exc}") from exc
