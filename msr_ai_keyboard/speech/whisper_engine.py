"""Offline multilingual transcription with a user-supplied faster-whisper model."""
from __future__ import annotations

from pathlib import Path
import re
import wave
from collections.abc import Callable
from typing import Any


class WhisperRuntimeUnavailable(RuntimeError):
    """Raised when the optional faster-whisper runtime is not installed."""


class WhisperModelError(RuntimeError):
    """Raised when a local Whisper model or audio file is invalid."""


def validate_whisper_model(path: str | Path) -> Path:
    model_dir = Path(path).expanduser().resolve()
    if not model_dir.is_dir():
        raise WhisperModelError("Choose an extracted local faster-whisper model directory.")
    required_files = ("model.bin", "config.json", "tokenizer.json")
    missing = [name for name in required_files if not (model_dir / name).is_file()]
    if missing:
        raise WhisperModelError(
            "The local model folder is missing required files: "
            + ", ".join(missing)
            + ". A model name or remote repository ID is not accepted."
        )
    return model_dir


def validate_wav_file(path: str | Path, *, max_duration_seconds: int = 1800) -> Path:
    audio = Path(path).expanduser().resolve()
    if not audio.is_file() or audio.suffix.lower() != ".wav":
        raise WhisperModelError("Choose an existing WAV audio file.")
    try:
        with wave.open(str(audio), "rb") as wav_file:
            if wav_file.getnchannels() not in (1, 2):
                raise WhisperModelError("WAV audio must be mono or stereo.")
            if wav_file.getframerate() < 8000 or wav_file.getframerate() > 96000:
                raise WhisperModelError("WAV sample rate must be between 8 kHz and 96 kHz.")
            duration = wav_file.getnframes() / float(wav_file.getframerate())
    except (wave.Error, EOFError) as exc:
        raise WhisperModelError("The selected WAV file is invalid or unsupported.") from exc
    if duration <= 0 or duration > max_duration_seconds:
        raise WhisperModelError("Audio duration must be greater than zero and no longer than 30 minutes.")
    return audio


def transcribe_wav(
    audio_path: str | Path,
    model_path: str | Path,
    *,
    language: str | None = None,
    cpu_threads: int = 0,
    model_factory: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    audio = validate_wav_file(audio_path)
    model_dir = validate_whisper_model(model_path)
    if language is not None and not re.fullmatch(r"[a-z]{2,3}", language):
        raise WhisperModelError("Language must be a two- or three-letter code such as 'ta' or 'en'.")
    if cpu_threads < 0 or cpu_threads > 64:
        raise WhisperModelError("CPU threads must be between 0 (automatic) and 64.")

    if model_factory is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise WhisperRuntimeUnavailable(
                'Install the optional multilingual speech extra: python -m pip install -e ".[whisper]"'
            ) from exc
        model_factory = WhisperModel

    try:
        model = model_factory(
            str(model_dir),
            device="cpu",
            compute_type="int8",
            cpu_threads=cpu_threads,
            local_files_only=True,
        )
        segments, info = model.transcribe(
            str(audio),
            language=language,
            beam_size=5,
            vad_filter=True,
        )
        text_parts = [segment.text.strip() for segment in segments if segment.text.strip()]
    except Exception as exc:
        raise WhisperModelError(
            "Local Whisper transcription failed. Check the model files and WAV audio."
        ) from exc

    return {
        "audio_file": audio.name,
        "model_directory": model_dir.name,
        "requested_language": language or "auto",
        "detected_language": getattr(info, "language", None),
        "language_probability": round(float(getattr(info, "language_probability", 0.0)), 4),
        "duration_seconds": round(float(getattr(info, "duration", 0.0)), 2),
        "device": "cpu",
        "compute_type": "int8",
        "transcript": " ".join(text_parts).strip(),
    }
