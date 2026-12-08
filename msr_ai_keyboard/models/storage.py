"""Local model storage paths, selection settings, and validation."""
import json
import os
from pathlib import Path


def application_data_directory() -> Path:
    """Return a per-user application data directory."""
    if os.name == "nt":
        base = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / "MSR Tech" / "AI Keyboard"
    path.mkdir(parents=True, exist_ok=True)
    return path


def model_directory() -> Path:
    """Return the per-user model directory without requiring administrator access."""
    path = application_data_directory() / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def selected_model_path() -> Path | None:
    """Read the last model selected inside the desktop application."""
    settings_file = application_data_directory() / "settings.json"
    if not settings_file.is_file():
        return None
    try:
        data = json.loads(settings_file.read_text(encoding="utf-8"))
        value = data.get("model_path")
        if not isinstance(value, str) or not value.strip():
            return None
        candidate = Path(value).expanduser()
        return candidate if candidate.is_file() else None
    except (OSError, ValueError, TypeError):
        return None


def save_selected_model(path: str | Path) -> Path:
    """Persist the user's selected GGUF model path."""
    model = validate_gguf(path)
    settings_file = application_data_directory() / "settings.json"
    settings_file.write_text(
        json.dumps({"model_path": str(model)}, indent=2),
        encoding="utf-8",
    )
    return model


def validate_gguf(path: str | Path) -> Path:
    """Validate that a selected local model is a readable GGUF file."""
    model = Path(path).expanduser().resolve()
    if not model.is_file():
        raise FileNotFoundError(f"Model file not found: {model}")
    if model.suffix.lower() != ".gguf":
        raise ValueError("Select a GGUF model file (.gguf).")
    if model.stat().st_size < 1024 * 1024:
        raise ValueError("The selected model file is unexpectedly small.")
    return model


def selected_speech_model_path() -> Path | None:
    """Read the last selected local Vosk model directory."""
    settings_file = application_data_directory() / "speech_settings.json"
    if not settings_file.is_file():
        return None
    try:
        data = json.loads(settings_file.read_text(encoding="utf-8"))
        value = data.get("speech_model_path")
        if not isinstance(value, str) or not value.strip():
            return None
        candidate = Path(value).expanduser()
        return candidate if candidate.is_dir() else None
    except (OSError, ValueError, TypeError):
        return None


def save_speech_model_path(path: str | Path) -> Path:
    """Persist a selected offline speech model folder."""
    model = Path(path).expanduser().resolve()
    if not model.is_dir():
        raise FileNotFoundError(f"Speech model directory not found: {model}")
    if not (model / "am").is_dir() or not (model / "conf").is_dir():
        raise ValueError("Select the extracted Vosk model folder containing 'am' and 'conf'.")
    settings_file = application_data_directory() / "speech_settings.json"
    settings_file.write_text(
        json.dumps({"speech_model_path": str(model)}, indent=2),
        encoding="utf-8",
    )
    return model


def selected_tts_model_path() -> Path | None:
    """Read the last selected local Piper voice model."""
    settings_file = application_data_directory() / "tts_settings.json"
    if not settings_file.is_file():
        return None
    try:
        data = json.loads(settings_file.read_text(encoding="utf-8"))
        value = data.get("tts_model_path")
        if not isinstance(value, str) or not value.strip():
            return None
        candidate = Path(value).expanduser()
        return candidate if candidate.is_file() and Path(f"{candidate}.json").is_file() else None
    except (OSError, ValueError, TypeError):
        return None


def save_tts_model_path(path: str | Path) -> Path:
    """Validate and persist a Piper ONNX voice model path."""
    from msr_ai_keyboard.speech.piper_engine import validate_voice_model

    model = validate_voice_model(path)
    settings_file = application_data_directory() / "tts_settings.json"
    settings_file.write_text(
        json.dumps({"tts_model_path": str(model)}, indent=2),
        encoding="utf-8",
    )
    return model


def selected_whisper_model_path() -> Path | None:
    """Read the last selected local faster-whisper model directory."""
    settings_file = application_data_directory() / "whisper_settings.json"
    if not settings_file.is_file():
        return None
    try:
        from msr_ai_keyboard.speech.whisper_engine import validate_whisper_model

        data = json.loads(settings_file.read_text(encoding="utf-8"))
        value = data.get("whisper_model_path")
        if not isinstance(value, str) or not value.strip():
            return None
        return validate_whisper_model(value)
    except (OSError, ValueError, TypeError, RuntimeError):
        return None


def save_whisper_model_path(path: str | Path) -> Path:
    """Validate and persist a local faster-whisper model directory."""
    from msr_ai_keyboard.speech.whisper_engine import validate_whisper_model

    model = validate_whisper_model(path)
    settings_file = application_data_directory() / "whisper_settings.json"
    settings_file.write_text(
        json.dumps({"whisper_model_path": str(model)}, indent=2),
        encoding="utf-8",
    )
    return model
