"""Background worker for an explicitly approved file download."""
import threading

from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.downloads.controller import download_file


class FileDownloadThread(QThread):
    completed = Signal(str)
    failed = Signal(str)
    progress = Signal(str)

    def __init__(self, url: str, destination: str, parent=None) -> None:
        super().__init__(parent)
        self._url = url
        self._destination = destination
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        try:
            path = download_file(
                self._url,
                self._destination,
                cancel_event=self._cancel_event,
                progress_callback=self._report_progress,
            )
            self.completed.emit(str(path))
        except Exception as exc:
            self.failed.emit(str(exc))

    def _report_progress(self, received: int, total: int | None) -> None:
        if total:
            percent = min(100, int(received * 100 / total))
            message = f"Downloading… {percent}% ({received:,}/{total:,} bytes)"
        else:
            message = f"Downloading… {received:,} bytes received"
        self.progress.emit(message)
