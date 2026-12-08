"""Load a local GGUF model without blocking the Qt interface."""
import logging

from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.providers.local import LocalAIProvider


class ModelLoadThread(QThread):
    """Create the embedded local provider on a worker thread."""

    model_ready = Signal(object)
    load_failed = Signal(str)

    def __init__(self, model_path: str, parent=None) -> None:
        super().__init__(parent)
        self.model_path = model_path
        self._logger = logging.getLogger("msr_ai_keyboard.models")

    def run(self) -> None:
        try:
            provider = LocalAIProvider(self.model_path)
            self.model_ready.emit(provider)
        except Exception as exc:
            self._logger.error(
                "Local model load failed",
                extra={
                    "event": "local_model_load_failed",
                    "exception_type": type(exc).__name__,
                    "command_status": "failed",
                },
            )
            self.load_failed.emit(
                "The model could not be loaded. Check that the GGUF file is valid "
                "and that your computer has enough available memory."
            )
