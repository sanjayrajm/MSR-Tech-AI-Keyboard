# Phase 07 — Local Text-to-Speech

## Goal
Add optional, in-process offline speech output. No cloud endpoint, API key, Ollama service, or remote speech service is used.

## Design
- Piper provides local neural text-to-speech using an ONNX voice model.
- The user chooses a local ONNX voice file; its matching JSON configuration must remain beside it.
- The selected voice path is saved in the per-user application data directory.
- Synthesis and playback run in a Qt worker thread so the UI remains responsive.
- Audio is streamed to the selected local output device through sounddevice.
- The user explicitly clicks Speak; playback can be stopped. Assistant replies are never spoken automatically.
- Generated WAV audio is temporary and is deleted when playback ends.

## Install
    python -m pip install -e ".[tts]"

Download a Piper voice from the official voice catalogue or another trusted catalogue. Review the voice's own license and provenance. Keep the ONNX and JSON files together.

## Language note
Piper has community and official voice models for multiple languages. Tamil availability depends on the specific voice catalogue and revision; the app does not bundle a Tamil model. Test the selected voice with Tamil text before relying on it. The starter workflow uses a compatible English voice.

## Validation
Unit tests cover voice-file validation, empty text, local Piper loading, and missing optional runtime handling. Actual sound-device playback and voice quality must be checked on the target Windows computer.
