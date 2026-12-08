from datetime import timezone
import pytest
from msr_ai_keyboard.core.models import ChatMessage


def test_create_message_trims_content_and_uses_utc() -> None:
    message = ChatMessage.create("user", "  Vanakkam  ")
    assert message.content == "Vanakkam"
    assert message.role == "user"
    assert message.created_at.tzinfo == timezone.utc


def test_create_message_rejects_blank_content() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        ChatMessage.create("user", "   ")
