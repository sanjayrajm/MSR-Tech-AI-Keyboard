import os

import pytest

from msr_ai_keyboard.models.storage import model_directory, validate_gguf


def test_model_directory_is_created_under_user_data(monkeypatch, tmp_path) -> None:
    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    result = model_directory()

    assert result == tmp_path / "MSR Tech" / "AI Keyboard" / "models"
    assert result.is_dir()


def test_validate_gguf_accepts_model_file(tmp_path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"x" * (1024 * 1024))

    assert validate_gguf(model) == model.resolve()


def test_validate_gguf_rejects_wrong_extension(tmp_path) -> None:
    model = tmp_path / "model.bin"
    model.write_bytes(b"x" * (1024 * 1024))

    with pytest.raises(ValueError, match="GGUF"):
        validate_gguf(model)


def test_validate_gguf_rejects_tiny_file(tmp_path) -> None:
    model = tmp_path / "model.gguf"
    model.write_bytes(b"small")

    with pytest.raises(ValueError, match="small"):
        validate_gguf(model)


def test_selected_model_path_is_saved_and_loaded(monkeypatch, tmp_path) -> None:
    from msr_ai_keyboard.models.storage import save_selected_model, selected_model_path

    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    model = tmp_path / "sample.gguf"
    model.write_bytes(b"x" * (1024 * 1024))

    saved = save_selected_model(model)

    assert saved == model.resolve()
    assert selected_model_path() == model.resolve()


def test_speech_model_path_is_saved_and_loaded(monkeypatch, tmp_path):
    from msr_ai_keyboard.models.storage import (
        save_speech_model_path,
        selected_speech_model_path,
    )

    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    model = tmp_path / "vosk-model"
    (model / "am").mkdir(parents=True)
    (model / "conf").mkdir()

    assert save_speech_model_path(model) == model.resolve()
    assert selected_speech_model_path() == model.resolve()


def test_speech_model_path_rejects_non_vosk_folder(monkeypatch, tmp_path):
    from msr_ai_keyboard.models.storage import save_speech_model_path

    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    model = tmp_path / "wrong-model"
    model.mkdir()
    with pytest.raises(ValueError, match="Vosk"):
        save_speech_model_path(model)


def test_tts_model_path_is_saved_and_loaded(monkeypatch, tmp_path):
    from msr_ai_keyboard.models.storage import save_tts_model_path, selected_tts_model_path

    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    (tmp_path / "voice.onnx.json").write_text("{}", encoding="utf-8")

    assert save_tts_model_path(model) == model.resolve()
    assert selected_tts_model_path() == model.resolve()


def test_tts_model_path_rejects_missing_config(monkeypatch, tmp_path):
    from msr_ai_keyboard.models.storage import save_tts_model_path

    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    with pytest.raises(ValueError, match="configuration"):
        save_tts_model_path(model)


def test_whisper_model_path_is_saved_and_loaded(monkeypatch, tmp_path):
    from msr_ai_keyboard.models.storage import (
        save_whisper_model_path,
        selected_whisper_model_path,
    )

    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    model = tmp_path / "faster-whisper-small"
    model.mkdir()
    (model / "model.bin").write_bytes(b"model")
    (model / "config.json").write_text("{}", encoding="utf-8")
    (model / "tokenizer.json").write_text("{}", encoding="utf-8")

    assert save_whisper_model_path(model) == model.resolve()
    assert selected_whisper_model_path() == model.resolve()


def test_whisper_model_path_rejects_invalid_folder(monkeypatch, tmp_path):
    from msr_ai_keyboard.models.storage import save_whisper_model_path

    if os.name == "nt":
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    else:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    model = tmp_path / "not-whisper"
    model.mkdir()
    with pytest.raises(ValueError, match="model.bin"):
        save_whisper_model_path(model)
