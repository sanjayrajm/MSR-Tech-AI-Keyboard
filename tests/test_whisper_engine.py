from pathlib import Path
import wave
from types import SimpleNamespace

import pytest

from msr_ai_keyboard.speech.whisper_engine import (
    WhisperModelError,
    transcribe_wav,
    validate_wav_file,
    validate_whisper_model,
)


def make_wav(path: Path, *, seconds: int = 1):
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(bytes(32000 * seconds))


def make_model(path: Path):
    path.mkdir()
    (path / "model.bin").write_bytes(b"model")
    (path / "config.json").write_text("{}", encoding="utf-8")
    (path / "tokenizer.json").write_text("{}", encoding="utf-8")


def test_validate_model_requires_local_model_files(tmp_path):
    with pytest.raises(WhisperModelError, match="model.bin"):
        validate_whisper_model(tmp_path)


def test_validate_wav_accepts_pcm_file(tmp_path):
    audio = tmp_path / "sample.wav"
    make_wav(audio)
    assert validate_wav_file(audio) == audio.resolve()


def test_validate_wav_rejects_non_wav(tmp_path):
    audio = tmp_path / "sample.mp3"
    audio.write_bytes(b"fake")
    with pytest.raises(WhisperModelError, match="WAV"):
        validate_wav_file(audio)


def test_transcribe_uses_local_cpu_int8_and_language_hint(tmp_path):
    audio = tmp_path / "sample.wav"
    model_dir = tmp_path / "whisper-small"
    make_wav(audio)
    make_model(model_dir)
    calls = {}

    class FakeModel:
        def transcribe(self, audio_path, **kwargs):
            calls["audio"] = audio_path
            calls["transcribe"] = kwargs
            return iter([SimpleNamespace(text=" வணக்கம் "), SimpleNamespace(text="தமிழ்")]), SimpleNamespace(
                language="ta", language_probability=0.98, duration=1.0
            )

    def factory(model_path, **kwargs):
        calls["model_path"] = model_path
        calls["factory"] = kwargs
        return FakeModel()

    result = transcribe_wav(audio, model_dir, language="ta", model_factory=factory)

    assert calls["factory"]["device"] == "cpu"
    assert calls["factory"]["compute_type"] == "int8"
    assert calls["factory"]["local_files_only"] is True
    assert calls["transcribe"]["language"] == "ta"
    assert result["detected_language"] == "ta"
    assert result["transcript"] == "வணக்கம் தமிழ்"


def test_transcribe_rejects_invalid_language(tmp_path):
    audio = tmp_path / "sample.wav"
    model_dir = tmp_path / "model"
    make_wav(audio)
    make_model(model_dir)
    with pytest.raises(WhisperModelError, match="Language"):
        transcribe_wav(audio, model_dir, language="../en")
