"""Local model storage paths and validation."""
import os
from pathlib import Path


def model_directory() -> Path:
    """Return the per-user model directory without requiring administrator access."""
    if os.name == "nt":
        base = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / "MSR Tech" / "AI Keyboard" / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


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
