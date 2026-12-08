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
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    provider = GeminiProvider.from_environment()

    assert provider.model == "test-model"


def test_provider_sends_chat_history_and_returns_text(monkeypatch) -> None:
    captured = {}

    class FakeModels:
        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(text="  Hello from Gemini  ")

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    monkeypatch.setattr("msr_ai_keyboard.providers.gemini.genai.Client", FakeClient)
    provider = GeminiProvider("test-key", "test-model")
    messages = [
        ChatMessage.create("user", "Hello"),
        ChatMessage.create("assistant", "Hi there"),
        ChatMessage.create("user", "How are you?"),
    ]

    result = provider.generate_reply(messages)

    assert result == "Hello from Gemini"
    assert captured["model"] == "test-model"
    assert captured["contents"][0]["role"] == "user"
    assert captured["contents"][1]["role"] == "model"
    assert captured["contents"][2]["parts"][0]["text"] == "How are you?"


def test_provider_rejects_empty_response(monkeypatch) -> None:
    class FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text=" ")

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    monkeypatch.setattr("msr_ai_keyboard.providers.gemini.genai.Client", FakeClient)
    provider = GeminiProvider("test-key")

    with pytest.raises(ProviderResponseError):
        provider.generate_reply([ChatMessage.create("user", "Hello")])
