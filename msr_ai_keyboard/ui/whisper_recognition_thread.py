"""Live microphone capture followed by local multilingual Whisper transcription."""
from __future__ import annotations

import queue
import tempfile
import threading
import wave
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.speech.whisper_engine import transcribe_wav


class WhisperRecognitionThread(QThread):
    """Record a short microphone utterance and transcribe it locally on stop."""

    transcript_ready = Signal(str)
    recognition_error = Signal(str)

    def __init__(self, model_path: str | Path, language: str | None = None, parent=None):
        super().__init__(parent)
        self.model_path = Path(model_path)
        self.language = language
        self._stop_event = threading.Event()
        self._audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=256)
        self._sample_rate = 16000
        self._max_bytes = self._sample_rate * 2 * 60 * 30
        self._received_bytes = 0

    def stop(self) -> None:
        self._stop_event.set()

    def _audio_callback(self, indata, frames, time_info, status) -> None:
        if status:
            pass
        payload = bytes(indata)
        if self._received_bytes + len(payload) > self._max_bytes:
            self._stop_event.set()
            return
        self._received_bytes += len(payload)
        try:
            self._audio_queue.put_nowait(payload)
        except queue.Full:
            self._stop_event.set()

    def run(self) -> None:
        try:
            import sounddevice as sd
        except ImportError:
            self.recognition_error.emit(
                'Microphone support is missing. Install it with python -m pip install -e ".[speech,whisper]".'
            )
            return

        try:
            device = sd.query_devices(kind="input")
            sample_rate = int(device["default_samplerate"])
            if sample_rate < 8000 or sample_rate > 96000:
                raise RuntimeError("The selected microphone sample rate must be between 8 kHz and 96 kHz.")
            self._sample_rate = sample_rate
            self._max_bytes = sample_rate * 2 * 60 * 30
            chunks: list[bytes] = []
            with sd.RawInputStream(
                samplerate=sample_rate,
                blocksize=4000,
                dtype="int16",
                channels=1,
                callback=self._audio_callback,
            ):
                while not self._stop_event.is_set():
                    try:
                        chunks.append(self._audio_queue.get(timeout=0.2))
                    except queue.Empty:
                        continue
                while True:
                    try:
                        chunks.append(self._audio_queue.get_nowait())
                    except queue.Empty:
                        break

            if not chunks:
                self.recognition_error.emit("No microphone audio was captured.")
                return
            with tempfile.TemporaryDirectory(prefix="msr-whisper-") as directory:
                wav_path = Path(directory) / "microphone.wav"
                with wave.open(str(wav_path), "wb") as wav_file:
                    wav_file.setnchannels(1)
                    wav_file.setsampwidth(2)
                    wav_file.setframerate(self._sample_rate)
                    wav_file.writeframes(b"".join(chunks))
                result = transcribe_wav(
                    wav_path,
                    self.model_path,
                    language=self.language,
                )
                transcript = result["transcript"]
                if transcript:
                    self.transcript_ready.emit(transcript)
                else:
                    self.recognition_error.emit("No speech was recognized. Try speaking more clearly.")
        except Exception as exc:
            self.recognition_error.emit(f"Offline Whisper microphone transcription failed: {exc}")
