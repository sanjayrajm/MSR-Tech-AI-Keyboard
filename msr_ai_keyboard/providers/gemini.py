"""Google Gemini provider implementation using the Interactions API."""
import os
from collections.abc import Sequence

from google import genai

from msr_ai_keyboard.core.models import ChatMessage


class ProviderConfigurationError(RuntimeError):
    """Raised when an AI provider is not configured correctly."""


class ProviderResponseError(RuntimeError):
    """Raised when a provider returns no usable text."""


class GeminiProvider:
    """Gemini Developer API adapter with client-managed conversation history.

    The API key is read from GEMINI_API_KEY (or GOOGLE_API_KEY) and is never
    stored in source code. The model can be changed with GEMINI_MODEL. History
    is kept in this process and sent with store=False, rather than being saved
    as a server-side interaction.
    """

    def __init__(self, api_key: str, model: str = "gemini-3.8-flash") -> None:
        if not api_key.strip():
            raise ProviderConfigurationError("Gemini API key is missing.")
        self.model = model.strip() or "gemini-3.8-flash"
        self._client = genai.Client(api_key=api_key)
        self._history: list[dict[str, object]] = []

    @classmethod
    def from_environment(cls) -> "GeminiProvider":
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ProviderConfigurationError(
                "Set GEMINI_API_KEY or GOOGLE_API_KEY to enable Gemini."
            )
        model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
        return cls(api_key=api_key, model=model)

    def reset_conversation(self) -> None:
        """Clear local provider history when the user starts a new chat."""
        self._history.clear()

    def generate_reply(self, messages: Sequence[ChatMessage]) -> str:
        latest_user_message = next(
            (message for message in reversed(messages) if message.role == "user"),
            None,
        )
        if latest_user_message is None:
            raise ValueError("At least one user message is required.")

        user_step = {
            "type": "user_input",
            "content": [{"type": "text", "text": latest_user_message.content}],
        }
        request_history = [*self._history, user_step]
        interaction = self._client.interactions.create(
            model=self.model,
            store=False,
            input=request_history,
        )
        reply = interaction.output_text
        if not reply or not reply.strip():
            raise ProviderResponseError("Gemini returned an empty text response.")

        self._history = [
            *request_history,
            *(step.model_dump() for step in interaction.steps),
        ]
        return reply.strip()
