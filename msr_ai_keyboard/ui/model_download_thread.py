"""Download a catalog model without blocking the Qt interface."""
import logging

from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.models.catalog import ModelSpec
from msr_ai_keyboard.models.downloader import download_public_model


class ModelDownloadThread(QThread):
    download_ready = Signal(str)
    download_failed = Signal(str)

    def __init__(self, model: ModelSpec, parent=None) -> None:
        super().__init__(parent)
        self.model = model
        self._logger = logging.getLogger("msr_ai_keyboard.models")

    def run(self) -> None:
        try:
            path = download_public_model(self.model.repo_id, self.model.filename)
            self.download_ready.emit(str(path))
        except Exception as exc:
            self._logger.error(
                "Model download failed",
                extra={
                    "event": "model_download_failed",
                    "exception_type": type(exc).__name__,
                    "command_status": "failed",
                },
            )
            self.download_failed.emit(
                "The model download failed. Check your internet connection, disk space, "
                "and the public model repository."
            )
