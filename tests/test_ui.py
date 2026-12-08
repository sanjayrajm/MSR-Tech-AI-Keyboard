import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QLabel

from msr_ai_keyboard.models.chat_store import LocalChatStore
from msr_ai_keyboard.ui.main_window import MainWindow


def test_main_window_opens_and_shows_local_model_setup(qt_app, tmp_path) -> None:
    window = MainWindow(chat_store=LocalChatStore(tmp_path / "chat.sqlite3"))
    window.show()
    qt_app.processEvents()

    assert window.windowTitle() == "MSR Tech AI Keyboard"
    assert window.input is not None
    assert window.mic_button.isEnabled() is True
    assert window.speak_button.isEnabled() is True
    assert window.speak_button.text() == "Read last reply"
    assert window.type_into_app_button.isEnabled() is True
    assert window.cancel_automation_button.isEnabled() is False
    assert window.browser_button.isEnabled() is True
    assert "offline Vosk" in window.mic_button.toolTip()
    assert window.message_layout.count() == 2
    assert any("No API key is needed" in label.text() for label in window.findChildren(QLabel))
    assert window.history.count() == 1

    window.close()


def test_send_message_without_model_explains_local_setup(qt_app, tmp_path) -> None:
    store = LocalChatStore(tmp_path / "chat.sqlite3")
    window = MainWindow(chat_store=store)
    window.input.setText("Hello")
    window._send_message()

    assert len(window.messages) == 2
    assert window.messages[0].role == "user"
    assert window.messages[0].content == "Hello"
    assert window.messages[1].role == "assistant"
    assert "No local AI model is loaded" in window.messages[1].content
    assert "Ollama" in window.messages[1].content
    assert window.input.text() == ""
    assert window.history.item(0).text() == "Hello"

    conversation_id = window.conversation_id
    window.close()

    reopened = MainWindow(chat_store=LocalChatStore(tmp_path / "chat.sqlite3"))
    assert reopened.conversation_id == conversation_id
    assert [(message.role, message.content) for message in reopened.messages] == [
        ("user", "Hello"),
        ("assistant", reopened.messages[1].content),
    ]
    assert "No local AI model is loaded" in reopened.messages[1].content

    reopened._new_chat()
    assert reopened.messages == []
    assert reopened.message_layout.count() == 2
    assert reopened.history.count() == 2
    reopened.close()
