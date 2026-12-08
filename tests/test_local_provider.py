from msr_ai_keyboard.core.models import ChatMessage
from msr_ai_keyboard.providers.local import LocalAIProvider


def test_local_provider_uses_embedded_engine_and_maps_chat_roles(monkeypatch, tmp_path) -> None:
    model = tmp_path / "test.gguf"
    model.write_bytes(b"x" * (1024 * 1024))
    captured = {}

    class FakeEngine:
        def __init__(self, model_path, **kwargs):
            captured["model_path"] = model_path

        def chat(self, messages):
            captured["messages"] = messages
            return "Local answer"

    monkeypatch.setattr("msr_ai_keyboard.providers.local.LocalInferenceEngine", FakeEngine)
    provider = LocalAIProvider(model)

    reply = provider.generate_reply([
        ChatMessage.create("user", "Hello"),
        ChatMessage.create("assistant", "Hi"),
        ChatMessage.create("user", "Explain this"),
    ])

    assert reply == "Local answer"
    assert captured["model_path"] == model.resolve()
    assert [item["role"] for item in captured["messages"]] == ["system", "user", "assistant", "user"]
    assert "msr-action" in captured["messages"][0]["content"]
    assert "Do not propose shell commands" in captured["messages"][0]["content"]
    assert captured["messages"][-1]["content"] == "Explain this"


def test_local_provider_reset_is_safe_noop(monkeypatch, tmp_path) -> None:
    model = tmp_path / "test.gguf"
    model.write_bytes(b"x" * (1024 * 1024))

    class FakeEngine:
        def __init__(self, model_path, **kwargs):
            pass

    monkeypatch.setattr("msr_ai_keyboard.providers.local.LocalInferenceEngine", FakeEngine)
    provider = LocalAIProvider(model)

    provider.reset_conversation()
