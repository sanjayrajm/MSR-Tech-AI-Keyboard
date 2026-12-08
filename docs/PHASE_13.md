# Phase 13 — Offline Tamil and multilingual speech foundation

## Added
- Added a second offline speech engine based on faster-whisper.
- It accepts an already-downloaded local faster-whisper model directory only. A model name or remote repository ID is rejected.
- CPU inference uses INT8 by default; no CUDA or GPU driver is required.
- Supports an explicit language hint such as Tamil `ta`, English `en`, or automatic language detection.
- Processes local WAV files up to 30 minutes, with mono/stereo PCM validation.
- Includes a CLI that writes a JSON result and can optionally save the transcript as UTF-8 text.
- Phase 14 extends this engine to microphone recording in the desktop application; see [Phase 14](PHASE_14.md).

## Install

Activate the project's Python environment, then install the optional extra:

    python -m pip install -e ".[whisper]"

Download a multilingual faster-whisper model once into a local folder. For example, using the Hugging Face CLI:

    hf download Systran/faster-whisper-small --local-dir "C:\Models\faster-whisper-small"

The download needs internet access. After the model files are present locally, transcription runs with `local_files_only=True` and does not contact a model hub. Do not pass a model repository name to the transcription command.

## Transcribe Tamil WAV audio

    python scripts/transcribe_local_wav.py --audio "C:\Audio\tamil-sample.wav" --model-dir "C:\Models\faster-whisper-small" --language ta --output "C:\Audio\transcript-ta.txt"

For automatic language detection, omit `--language`:

    python scripts/transcribe_local_wav.py --audio "C:\Audio\sample.wav" --model-dir "C:\Models\faster-whisper-small"

The tool prints detected language, language probability, audio duration, and transcript as JSON. Transcript output is UTF-8.

## Important scope and limitations
- This phase introduced offline WAV transcription. Live microphone integration was added in Phase 14 as an alternative to Vosk.
- Tamil recognition quality depends on the model size, audio clarity, accent, microphone, and code-switching. A language hint does not guarantee an accurate transcript.
- CPU INT8 is the supported initial path. It may be slower than Vosk and can use substantial RAM, especially with larger models.
- No audio or transcript is uploaded by this tool. Model download is a separate one-time internet operation.
- This phase does not add Tamil Piper voice support or claim that a particular Tamil TTS voice is available.

## Validation
- Unit tests use a fake model factory; they verify local-only loading, CPU INT8 configuration, Tamil language hint handling, WAV validation, and transcript extraction.
- Actual Tamil accuracy, speed, RAM usage, and microphone integration still require testing on the target Windows PC.
