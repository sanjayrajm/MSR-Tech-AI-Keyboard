import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from msr_ai_keyboard.core.models import ChatMessage
from msr_ai_keyboard.ui.ai_reply_thread import AIReplyThread


class FakeProvider:
    def generate_reply(self, messages):
        return "AI response"


class BrokenProvider:
    def generate_reply(self, messages):
        raise RuntimeError("private exception details")


def test_ai_reply_thread_emits_provider_reply(qt_app) -> None:
    received = []
    thread = AIReplyThread(FakeProvider(), [ChatMessage.create("user", "Hello")])
    thread.reply_ready.connect(received.append)

    thread.start()
    assert thread.wait(5000)
    qt_app.processEvents()

    assert received == ["AI response"]


def test_ai_reply_thread_emits_safe_error_message(qt_app) -> None:
    received = []
    thread = AIReplyThread(BrokenProvider(), [ChatMessage.create("user", "Hello")])
    thread.request_failed.connect(received.append)

    thread.start()
    assert thread.wait(5000)
    qt_app.processEvents()

    assert len(received) == 1
    assert "couldn't generate a response with the local model" in received[0]
    assert "private exception details" not in received[0]
