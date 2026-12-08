"""Run network-backed AI generation outside the Qt UI thread."""
import logging
from collections.abc import Sequence

from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.core.models import ChatMessage
from msr_ai_keyboard.providers.base import AIProvider


class AIReplyThread(QThread):
    """Generate one AI reply without freezing the desktop interface."""

    reply_ready = Signal(str)
    request_failed = Signal(str)

    def __init__(
        self,
        provider: AIProvider,
        messages: Sequence[ChatMessage],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._provider = provider
        self._messages = tuple(messages)
        self._logger = logging.getLogger("msr_ai_keyboard.ai")

    def run(self) -> None:
        try:
            reply = self._provider.generate_reply(self._messages)
            self.reply_ready.emit(reply)
        except Exception as exc:
            self._logger.error(
                "AI provider request failed",
                extra={
                    "event": "local_inference_failed",
                    "exception_type": type(exc).__name__,
                    "command_status": "failed",
                },
            )
            self.request_failed.emit(
                "I couldn't generate a response with the local model. Check the model file "
                "and available system memory, then try again."
            )
