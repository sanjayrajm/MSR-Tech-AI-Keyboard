from pathlib import Path
from unittest.mock import MagicMock
import sys

import pytest

from msr_ai_keyboard.speech.piper_engine import (
    TTSModelError,
    TTSRuntimeUnavailable,
    synthesize_to_wav,
    validate_voice_model,
)


def test_validate_voice_model_accepts_model_and_config(tmp_path):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    Path(f"{model}.json").write_text("{}", encoding="utf-8")

    assert validate_voice_model(model) == model.resolve()


def test_validate_voice_model_requires_onnx_config(tmp_path):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")

    with pytest.raises(TTSModelError, match="configuration"):
        validate_voice_model(model)


def test_validate_voice_model_rejects_wrong_extension(tmp_path):
    model = tmp_path / "voice.bin"
    model.write_bytes(b"model")

    with pytest.raises(TTSModelError, match="onnx"):
        validate_voice_model(model)


def test_synthesize_to_wav_uses_local_piper_model(tmp_path, monkeypatch):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    Path(f"{model}.json").write_text("{}", encoding="utf-8")
    output = tmp_path / "speech.wav"

    fake_voice = MagicMock()
    def write_valid_wav_header(text, wav):
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(22050)
        wav.writeframes(b"\\x00\\x00")

    fake_voice.synthesize_wav.side_effect = write_valid_wav_header
    fake_piper = MagicMock(PiperVoice=MagicMock(load=MagicMock(return_value=fake_voice)))
    monkeypatch.setitem(sys.modules, "piper", fake_piper)

    assert synthesize_to_wav("Hello", model, output) == output
    fake_voice.synthesize_wav.assert_called_once()


def test_synthesize_to_wav_rejects_empty_text(tmp_path):
    with pytest.raises(ValueError, match="empty"):
        synthesize_to_wav("  ", tmp_path / "missing.onnx", tmp_path / "out.wav")


def test_synthesize_to_wav_reports_missing_runtime(tmp_path, monkeypatch):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    Path(f"{model}.json").write_text("{}", encoding="utf-8")
    monkeypatch.setitem(sys.modules, "piper", None)

    with pytest.raises(TTSRuntimeUnavailable):
        synthesize_to_wav("Hello", model, tmp_path / "out.wav")
