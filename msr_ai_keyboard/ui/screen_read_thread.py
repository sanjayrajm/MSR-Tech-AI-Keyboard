"""Run user-triggered local screen capture/OCR away from the Qt UI thread."""
from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.vision.screen_reader import LocalScreenReader


class ScreenReadThread(QThread):
    screen_ready = Signal(object)
    screen_failed = Signal(str)

    def __init__(self, reader: LocalScreenReader | None = None, parent=None) -> None:
        super().__init__(parent)
        self._reader = reader or LocalScreenReader()

    def run(self) -> None:
        try:
            self.screen_ready.emit(self._reader.read_screen())
        except Exception as exc:
            self.screen_failed.emit(str(exc))
