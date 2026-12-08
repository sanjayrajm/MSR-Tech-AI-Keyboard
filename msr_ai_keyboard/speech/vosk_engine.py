"""Lazy-loaded Vosk adapter for offline speech recognition."""
from __future__ import annotations

import json
from pathlib import Path


class SpeechRuntimeUnavailable(RuntimeError):
    """Raised when optional offline speech dependencies are not installed."""


class SpeechModelError(RuntimeError):
    """Raised when the selected speech model cannot be loaded."""


def validate_speech_model(path: str | Path) -> Path:
    model_dir = Path(path).expanduser().resolve()
    if not model_dir.is_dir():
        raise FileNotFoundError(f"Speech model directory not found: {model_dir}")
    if not (model_dir / "am").is_dir() or not (model_dir / "conf").is_dir():
        raise ValueError(
            "This folder does not look like an extracted Vosk model. "
            "Choose the model's top-level folder containing 'am' and 'conf'."
        )
    return model_dir


def create_vosk_recognizer(model_path: str | Path, sample_rate: int):
    """Create a recognizer lazily so the desktop app works without speech extras."""
    model_dir = validate_speech_model(model_path)
    try:
        from vosk import KaldiRecognizer, Model, SetLogLevel
    except ImportError as exc:
        raise SpeechRuntimeUnavailable(
            "Offline voice packages are missing. Install the speech extra with "
            "'python -m pip install -e .[speech]'."
        ) from exc

    try:
        SetLogLevel(-1)
        model = Model(str(model_dir))
        recognizer = KaldiRecognizer(model, float(sample_rate))
        recognizer.SetWords(False)
        return model, recognizer
    except Exception as exc:
        raise SpeechModelError(f"Could not load the selected Vosk model: {exc}") from exc


def transcript_from_result(payload: str) -> str:
    """Safely extract recognized text from a Vosk JSON result."""
    try:
        result = json.loads(payload)
    except (TypeError, ValueError):
        return ""
    text = result.get("text", "") if isinstance(result, dict) else ""
    return text.strip() if isinstance(text, str) else ""
