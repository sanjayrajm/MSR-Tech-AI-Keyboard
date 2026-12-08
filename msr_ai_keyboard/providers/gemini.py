"""Google Gemini provider implementation."""
import os
from collections.abc import Sequence

from google import genai

from msr_ai_keyboard.core.models import ChatMessage


class ProviderConfigurationError(RuntimeError):
    """Raised when an AI provider is not configured correctly."""


class ProviderResponseError(RuntimeError):
    """Raised when a provider returns no usable text."""


class GeminiProvider:
    """Gemini Developer API adapter.

    The API key is read from GEMINI_API_KEY (or GOOGLE_API_KEY) and is never
    stored in source code. The model can be changed with GEMINI_MODEL.
    """

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        if not api_key.strip():
            raise ProviderConfigurationError("Gemini API key is missing.")
        self.model = model.strip() or "gemini-2.5-flash"
        self._client = genai.Client(api_key=api_key)

    @classmethod
    def from_environment(cls) -> "GeminiProvider":
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ProviderConfigurationError(
                "Set GEMINI_API_KEY or GOOGLE_API_KEY to enable Gemini."
            )
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        return cls(api_key=api_key, model=model)

    def generate_reply(self, messages: Sequence[ChatMessage]) -> str:
        if not messages:
            raise ValueError("At least one chat message is required.")

        contents = [
            {
                "role": "model" if message.role == "assistant" else "user",
                "parts": [{"text": message.content}],
            }
            for message in messages
        ]
        response = self._client.models.generate_content(
            model=self.model,
            contents=contents,
        )
        reply = response.text
        if not reply or not reply.strip():
            raise ProviderResponseError("Gemini returned an empty text response.")
        return reply.strip()
