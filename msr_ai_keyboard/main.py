"""Application entry point."""
import sys

from PySide6.QtWidgets import QApplication

from msr_ai_keyboard.core.logging_config import configure_logging
from msr_ai_keyboard.ui.main_window import MainWindow


def main() -> int:
    configure_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("MSR Tech AI Keyboard")
    app.setOrganizationName("MSR Tech")
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return app.exec()
