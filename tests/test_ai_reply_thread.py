import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication
from PySide6.QtTest import QSignalSpy

from msr_ai_keyboard.core.models import ChatMessage
from msr_ai_keyboard.ui.ai_reply_thread import AIReplyThread


class FakeProvider:
    def generate_reply(self, messages):
        return "AI response"


class BrokenProvider:
    def generate_reply(self, messages):
        raise RuntimeError("private exception details")


def test_ai_reply_thread_emits_provider_reply() -> None:
    app = QCoreApplication.instance() or QCoreApplication([])
    thread = AIReplyThread(FakeProvider(), [ChatMessage.create("user", "Hello")])
    spy = QSignalSpy(thread.reply_ready)

    thread.start()
    assert spy.wait(5000)
    thread.wait()
    app.processEvents()

    assert spy.at(0)[0] == "AI response"


def test_ai_reply_thread_emits_safe_error_message() -> None:
    app = QCoreApplication.instance() or QCoreApplication([])
    thread = AIReplyThread(BrokenProvider(), [ChatMessage.create("user", "Hello")])
    spy = QSignalSpy(thread.request_failed)

    thread.start()
    assert spy.wait(5000)
    thread.wait()
    app.processEvents()

    error_message = spy.at(0)[0]
    assert "couldn't reach the AI service" in error_message
    assert "private exception details" not in error_message
