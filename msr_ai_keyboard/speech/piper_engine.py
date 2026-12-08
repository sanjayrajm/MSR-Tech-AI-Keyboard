"""Local Piper neural text-to-speech engine helpers."""
from pathlib import Path


class TTSRuntimeUnavailable(RuntimeError):
    """Raised when the optional Piper/audio runtime is not installed."""


class TTSModelError(ValueError):
    """Raised when a selected Piper voice model is invalid."""


def validate_voice_model(path: str | Path) -> Path:
    """Validate a Piper ONNX voice and its adjacent JSON configuration."""
    model = Path(path).expanduser().resolve()
    if not model.is_file() or model.suffix.lower() != ".onnx":
        raise TTSModelError("Select a Piper voice model file ending in .onnx.")
    if not Path(f"{model}.json").is_file():
        raise TTSModelError("The matching .onnx.json voice configuration must be beside the model.")
    return model


def synthesize_to_wav(text: str, model_path: str | Path, output_path: str | Path) -> Path:
    """Synthesize text into a local WAV file using the selected Piper voice."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Text to speak cannot be empty.")
    model = validate_voice_model(model_path)
    try:
        from piper import PiperVoice
    except ImportError as exc:
        raise TTSRuntimeUnavailable(
            "Piper is not installed. Install the optional TTS dependencies with "
            'python -m pip install -e ".[tts]".'
        ) from exc

    voice = PiperVoice.load(str(model))
    import wave

    output = Path(output_path)
    with wave.open(str(output), "wb") as wav_file:
        voice.synthesize_wav(cleaned, wav_file)
    return output
