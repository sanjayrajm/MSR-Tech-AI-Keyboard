"""Typed contracts shared by the command orchestration layer."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal, Mapping
from uuid import uuid4


CommandSource = Literal["desktop", "voice", "api"]
CommandStatus = Literal[
    "completed",
    "needs_confirmation",
    "not_configured",
    "unsupported",
    "failed",
]


@dataclass(frozen=True, slots=True)
class CommandRequest:
    """A normalized request received from one of the app's input channels."""

    text: str
    source: CommandSource = "desktop"
    request_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    locale: str | None = None

    def __post_init__(self) -> None:
        cleaned = self.text.strip()
        if not cleaned:
            raise ValueError("Command text cannot be empty.")
        object.__setattr__(self, "text", cleaned)
        if not self.request_id.strip():
            raise ValueError("Request ID cannot be empty.")
        if self.created_at.tzinfo is None:
            raise ValueError("Command timestamp must be timezone-aware.")


@dataclass(frozen=True, slots=True)
class CommandResponse:
    """A safe, display-ready outcome from command processing."""

    status: CommandStatus
    message: str
    request_id: str
    requires_confirmation: bool = False
    data: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("Response message cannot be empty.")
        if not self.request_id.strip():
            raise ValueError("Response request ID cannot be empty.")
        if self.status == "needs_confirmation" and not self.requires_confirmation:
            raise ValueError("Confirmation status must require confirmation.")
