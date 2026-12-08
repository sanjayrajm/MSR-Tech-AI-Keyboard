"""Local AI provider backed by the in-process llama.cpp engine."""
from collections.abc import Sequence
from pathlib import Path

from msr_ai_keyboard.core.models import ChatMessage
from msr_ai_keyboard.models.storage import validate_gguf
from msr_ai_keyboard.runtime.local_engine import LocalInferenceEngine


class LocalAIProvider:
    """Generate chat replies locally without API keys or an external AI server."""

    def __init__(
        self,
        model_path: str | Path,
        *,
        context_size: int = 4096,
        threads: int | None = None,
        gpu_layers: int = 0,
    ) -> None:
        self.model_path = validate_gguf(model_path)
        self._engine = LocalInferenceEngine(
            self.model_path,
            context_size=context_size,
            threads=threads,
            gpu_layers=gpu_layers,
        )

    def generate_reply(self, messages: Sequence[ChatMessage]) -> str:
        conversation = [
            {"role": message.role, "content": message.content}
            for message in messages
            if message.role in {"user", "assistant", "system"}
        ]
        if not conversation or not any(item["role"] == "user" for item in conversation):
            raise ValueError("At least one user message is required.")
        return self._engine.chat(conversation)

    def reset_conversation(self) -> None:
        """No remote session exists; the UI owns and supplies local history."""
        return None
