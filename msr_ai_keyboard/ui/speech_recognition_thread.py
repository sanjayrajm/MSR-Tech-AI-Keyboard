"""Background microphone capture and offline Vosk transcription."""
from __future__ import annotations

import queue
import threading
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.speech.vosk_engine import (
    create_vosk_recognizer,
    transcript_from_result,
)


class SpeechRecognitionThread(QThread):
    transcript_ready = Signal(str)
    recognition_error = Signal(str)

    def __init__(self, model_path: str | Path, parent=None) -> None:
        super().__init__(parent)
        self.model_path = Path(model_path)
        self._stop_event = threading.Event()
        self._audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=40)

    def stop(self) -> None:
        self._stop_event.set()

    def _audio_callback(self, indata, frames, time_info, status) -> None:
        if status:
            # PortAudio status is informational; continue receiving valid frames.
            pass
        try:
            self._audio_queue.put_nowait(bytes(indata))
        except queue.Full:
            # Drop the oldest buffered frame to keep latency bounded.
            try:
                self._audio_queue.get_nowait()
                self._audio_queue.put_nowait(bytes(indata))
            except queue.Empty:
                pass

    def run(self) -> None:
        try:
            import sounddevice as sd
        except ImportError:
            self.recognition_error.emit(
                "Microphone package is missing. Install it with "
                "'python -m pip install -e .[speech]'."
            )
            return

        try:
            device = sd.query_devices(kind="input")
            sample_rate = int(device["default_samplerate"])
            if sample_rate <= 0:
                raise RuntimeError("The selected microphone reported an invalid sample rate.")
            model, recognizer = create_vosk_recognizer(self.model_path, sample_rate)
            # Keep the model alive for the entire recording session.
            _ = model
            with sd.RawInputStream(
                samplerate=sample_rate,
                blocksize=4000,
                dtype="int16",
                channels=1,
                callback=self._audio_callback,
            ):
                while not self._stop_event.is_set():
                    try:
                        audio = self._audio_queue.get(timeout=0.2)
                    except queue.Empty:
                        continue
                    if recognizer.AcceptWaveform(audio):
                        transcript = transcript_from_result(recognizer.Result())
                        if transcript:
                            self.transcript_ready.emit(transcript)

                final_text = transcript_from_result(recognizer.FinalResult())
                if final_text:
                    self.transcript_ready.emit(final_text)
        except Exception as exc:
            if not self._stop_event.is_set():
                self.recognition_error.emit(
                    f"Voice recognition stopped: {exc}. Check your microphone and model folder."
                )
