import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from msr_ai_keyboard.ui.main_window import MainWindow


def test_main_window_opens_and_shows_welcome_message() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    app.processEvents()

    assert window.windowTitle() == "MSR Tech AI Keyboard"
    assert window.input is not None
    assert window.mic_button.isEnabled() is False
    assert window.message_layout.count() == 2  # welcome message + stretch

    window.close()


def test_send_message_and_new_conversation() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()

    window.input.setText("Open Chrome")
    window._send_message()

    assert len(window.messages) == 1
    assert window.messages[0].content == "Open Chrome"
    assert window.input.text() == ""

    window._new_chat()
    assert window.messages == []
    assert window.message_layout.count() == 2

    window.close()
