# Phase 14 — Live multilingual voice integration

## Added
- The microphone button now offers two offline engines: Whisper (multilingual/Tamil) and Vosk (lightweight streaming recognition).
- Whisper mode records mono PCM using the microphone's default sample rate (8–96 kHz) in a background Qt worker. When the user presses Stop, the worker writes a temporary WAV, transcribes it with the selected local faster-whisper model, and deletes the temporary recording directory.
- The language picker offers automatic detection, Tamil, English, and Hindi.
- The selected Whisper model directory is persisted in `whisper_settings.json`; Vosk settings remain separate.
- The transcript is inserted into the chat composer. The user must review and press Send; voice input never sends automatically.
- Windows packaging diagnostics and PyInstaller collection now include faster-whisper and CTranslate2. Windows CI/release installs the Whisper optional extra.

## Setup on Windows

Pull the latest code and activate the project environment:

    git pull origin main
    .\.venv\Scripts\Activate.ps1
    python -m pip install -e ".[dev,speech,whisper]"

The extracted model directory must include `model.bin`, `config.json`, and `tokenizer.json`. Download the model once:

    hf download Systran/faster-whisper-small --local-dir "C:\Models\faster-whisper-small"

Start the app:

    python -m msr_ai_keyboard

Click the microphone, choose **Whisper — multilingual / Tamil**, select the extracted model folder, then choose Tamil or automatic detection. Speak and press Stop. Whisper transcribes after recording ends. Review the text in the composer before sending it.

For lightweight streaming recognition, choose Vosk instead. It requires its own extracted Vosk model folder.

## Privacy and resource notes
- Microphone capture and transcription happen locally. The audio is written to a temporary WAV only for the transcription operation and removed when the worker finishes.
- The Whisper model is not downloaded by the app. Download it separately before use; after that, the engine loads only from the selected local model directory.
- Whisper mode is stop-to-transcribe, not word-by-word streaming. A larger model may take significant time and RAM on CPU.
- The microphone recording worker buffers audio in memory while recording, with a 30-minute safety limit. Use short utterances while validating the feature.
- The transcript is not automatically submitted to the local AI model or any external service.

## Validation still required
- Confirm the selected microphone's default sample rate works on the target Windows PC.
- Measure load time, transcription latency, peak memory, and accuracy for Tamil, English, Hindi, and Tanglish.
- Test with background noise and longer utterances.
- Confirm packaged Windows build includes the native CTranslate2 runtime and starts successfully.
- Unit tests cover model-path persistence and microphone buffer behavior using test data; they do not prove real microphone or Tamil recognition quality.
