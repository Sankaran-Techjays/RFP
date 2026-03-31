import google.generativeai as genai
import json
from typing import Optional
from app.config import get_settings

settings = get_settings()


class LLMService:
    def __init__(self):
        if settings.gemini_api_key:
            genai.configure(api_key=settings.gemini_api_key)
            self.model = genai.GenerativeModel("gemini-2.0-flash")
        else:
            self.model = None

    def _ensure_configured(self):
        if not self.model:
            raise RuntimeError("Gemini API key not configured")

    def generate(self, prompt: str, max_retries: int = 3) -> str:
        """Generate text response from prompt."""
        self._ensure_configured()

        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(prompt)
                return response.text
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                continue

        raise RuntimeError("Failed to generate response after retries")

    def generate_json(self, prompt: str, max_retries: int = 3) -> dict:
        """Generate and parse JSON response."""
        self._ensure_configured()

        json_prompt = f"""{prompt}

IMPORTANT: Return ONLY valid JSON. No markdown, no explanation, just the JSON object."""

        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(json_prompt)
                text = response.text.strip()

                # Remove markdown code blocks if present
                if text.startswith("```json"):
                    text = text[7:]
                if text.startswith("```"):
                    text = text[3:]
                if text.endswith("```"):
                    text = text[:-3]

                return json.loads(text.strip())
            except json.JSONDecodeError:
                if attempt == max_retries - 1:
                    raise ValueError(f"Failed to parse JSON response: {text[:200]}")
                continue
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                continue

        raise RuntimeError("Failed to generate JSON response after retries")


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
