from msr_ai_keyboard.ui.whisper_recognition_thread import WhisperRecognitionThread


def test_whisper_microphone_callback_queues_pcm_audio(tmp_path):
    worker = WhisperRecognitionThread(tmp_path)
    worker._audio_callback(b"\x00\x00" * 16, 16, None, None)

    assert worker._audio_queue.get_nowait() == b"\x00\x00" * 16
    assert worker._received_bytes == 32


def test_whisper_microphone_callback_stops_if_queue_overflows(tmp_path):
    worker = WhisperRecognitionThread(tmp_path)
    for _ in range(worker._audio_queue.maxsize):
        worker._audio_queue.put_nowait(b"frame")

    worker._audio_callback(b"overflow", 1, None, None)

    assert worker._stop_event.is_set()
