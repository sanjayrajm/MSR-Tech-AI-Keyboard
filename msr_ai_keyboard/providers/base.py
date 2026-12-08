"""Provider-independent AI chat interface."""
from typing import Protocol, Sequence

from msr_ai_keyboard.core.models import ChatMessage


class AIProvider(Protocol):
    """Contract implemented by hosted or local language-model providers."""

    def generate_reply(self, messages: Sequence[ChatMessage]) -> str:
        """Generate an assistant reply from the conversation history."""

    def reset_conversation(self) -> None:
        """Clear provider-side in-memory state for a new conversation."""
