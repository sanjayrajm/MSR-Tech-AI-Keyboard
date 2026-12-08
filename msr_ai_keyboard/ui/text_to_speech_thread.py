"""Synthesize and play local speech without blocking the Qt interface."""
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.speech.piper_engine import synthesize_to_wav


class TextToSpeechThread(QThread):
    """Generate a WAV with Piper and play it through the local audio device."""

    playback_error = Signal(str)

    def __init__(self, text: str, model_path: str | Path, parent=None) -> None:
        super().__init__(parent)
        self._text = text
        self._model_path = Path(model_path)
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True

    def run(self) -> None:
        try:
            import sounddevice as sd
        except ImportError:
            self.playback_error.emit(
                "Audio playback is unavailable. Install the optional TTS dependencies."
            )
            return

        try:
            with tempfile.TemporaryDirectory(prefix="msr-tts-") as directory:
                wav_path = synthesize_to_wav(
                    self._text, self._model_path, Path(directory) / "speech.wav"
                )
                with wave.open(str(wav_path), "rb") as audio:
                    if audio.getsampwidth() != 2:
                        raise RuntimeError("Piper returned an unsupported audio sample format.")
                    with sd.RawOutputStream(
                        samplerate=audio.getframerate(),
                        channels=audio.getnchannels(),
                        dtype="int16",
                    ) as output:
                        while not self._stop_requested:
                            frames = audio.readframes(4096)
                            if not frames:
                                break
                            output.write(frames)
        except Exception as exc:
            self.playback_error.emit(f"Offline speech playback failed: {exc}")
