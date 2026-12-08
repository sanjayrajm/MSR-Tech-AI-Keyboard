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
