from types import SimpleNamespace

import pytest

from msr_ai_keyboard.core.models import ChatMessage
from msr_ai_keyboard.providers.gemini import (
    GeminiProvider,
    ProviderConfigurationError,
    ProviderResponseError,
)


def test_provider_requires_api_key() -> None:
    with pytest.raises(ProviderConfigurationError):
        GeminiProvider("")


def test_provider_reads_api_key_and_model_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    provider = GeminiProvider.from_environment()

    assert provider.model == "gemini-3.8-flash"


def test_provider_uses_interactions_api_and_preserves_local_history(monkeypatch) -> None:
    captured = []

    class FakeStep:
        def model_dump(self):
            return {
                "type": "model_output",
                "content": [{"type": "text", "text": "Hello from Gemini"}],
            }

    class FakeInteractions:
        def create(self, **kwargs):
            captured.append(kwargs)
            return SimpleNamespace(output_text="  Hello from Gemini  ", steps=[FakeStep()])

    class FakeClient:
        def __init__(self, api_key):
            self.interactions = FakeInteractions()

    monkeypatch.setattr("msr_ai_keyboard.providers.gemini.genai.Client", FakeClient)
    provider = GeminiProvider("test-key", "test-model")
    first_turn = [ChatMessage.create("user", "Hello")]

    result = provider.generate_reply(first_turn)
    assert result == "Hello from Gemini"
    assert captured[0]["model"] == "test-model"
    assert captured[0]["store"] is False
    assert captured[0]["input"] == [
        {
            "type": "user_input",
            "content": [{"type": "text", "text": "Hello"}],
        }
    ]

    second_turn = [
        *first_turn,
        ChatMessage.create("assistant", "Hello from Gemini"),
        ChatMessage.create("user", "How are you?"),
    ]
    provider.generate_reply(second_turn)

    second_history = captured[1]["input"]
    assert second_history[0]["type"] == "user_input"
    assert second_history[1]["type"] == "model_output"
    assert second_history[2]["content"][0]["text"] == "How are you?"


def test_provider_reset_clears_conversation_history(monkeypatch) -> None:
    captured = []

    class FakeStep:
        def model_dump(self):
            return {"type": "model_output", "content": [{"type": "text", "text": "OK"}]}

    class FakeInteractions:
        def create(self, **kwargs):
            captured.append(kwargs)
            return SimpleNamespace(output_text="OK", steps=[FakeStep()])

    class FakeClient:
        def __init__(self, api_key):
            self.interactions = FakeInteractions()

    monkeypatch.setattr("msr_ai_keyboard.providers.gemini.genai.Client", FakeClient)
    provider = GeminiProvider("test-key")
    provider.generate_reply([ChatMessage.create("user", "First chat")])
    provider.reset_conversation()
    provider.generate_reply([ChatMessage.create("user", "New chat")])

    assert len(captured[1]["input"]) == 1
    assert captured[1]["input"][0]["content"][0]["text"] == "New chat"


def test_provider_rejects_empty_response(monkeypatch) -> None:
    class FakeInteractions:
        def create(self, **kwargs):
            return SimpleNamespace(output_text=" ", steps=[])

    class FakeClient:
        def __init__(self, api_key):
            self.interactions = FakeInteractions()

    monkeypatch.setattr("msr_ai_keyboard.providers.gemini.genai.Client", FakeClient)
    provider = GeminiProvider("test-key")

    with pytest.raises(ProviderResponseError):
        provider.generate_reply([ChatMessage.create("user", "Hello")])


def test_provider_requires_a_user_message(monkeypatch) -> None:
    class FakeClient:
        def __init__(self, api_key):
            self.interactions = object()

    monkeypatch.setattr("msr_ai_keyboard.providers.gemini.genai.Client", FakeClient)
    provider = GeminiProvider("test-key")

    with pytest.raises(ValueError, match="user message"):
        provider.generate_reply([])
