"""UI-independent conversation models."""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal


@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime

    @classmethod
    def create(cls, role: Literal["user", "assistant"], content: str) -> "ChatMessage":
        cleaned = content.strip()
        if not cleaned:
            raise ValueError("Message content cannot be empty.")
        return cls(role=role, content=cleaned, created_at=datetime.now(timezone.utc))
