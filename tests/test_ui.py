import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel

from msr_ai_keyboard.ui.main_window import MainWindow


def test_main_window_opens_and_shows_local_model_setup() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    app.processEvents()

    assert window.windowTitle() == "MSR Tech AI Keyboard"
    assert window.input is not None
    assert window.mic_button.isEnabled() is False
    assert window.message_layout.count() == 2
    assert any("No API key is needed" in label.text() for label in window.findChildren(QLabel))

    window.close()


def test_send_message_without_model_explains_local_setup() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()

    window.input.setText("Hello")
    window._send_message()

    assert len(window.messages) == 2
    assert window.messages[0].role == "user"
    assert window.messages[0].content == "Hello"
    assert window.messages[1].role == "assistant"
    assert "No local AI model is loaded" in window.messages[1].content
    assert "Ollama" in window.messages[1].content
    assert window.input.text() == ""

    window._new_chat()
    assert window.messages == []
    assert window.message_layout.count() == 2

    window.close()
