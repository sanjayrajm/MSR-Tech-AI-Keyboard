"""Application entry point."""
import sys
from PySide6.QtWidgets import QApplication
from msr_ai_keyboard.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("MSR Tech AI Keyboard")
    app.setOrganizationName("MSR Tech")
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return app.exec()
