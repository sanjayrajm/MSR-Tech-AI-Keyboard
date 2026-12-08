"""Run public web search outside the Qt UI thread."""
from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.search.web_search import search_web


class WebSearchThread(QThread):
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, query: str, parent=None) -> None:
        super().__init__(parent)
        self._query = query

    def run(self) -> None:
        try:
            self.completed.emit(search_web(self._query))
        except Exception as exc:
            self.failed.emit(str(exc))
