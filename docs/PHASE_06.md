# Phase 6 — Offline voice input

## Architecture

```text
Microphone
   |
PortAudio / sounddevice
   |
Background QThread (bounded audio queue)
   |
Vosk streaming recognizer (in-process)
   |
Transcript signal
   |
Chat composer (user reviews and presses Send)
```

## Implemented

- Optional Vosk and sounddevice dependencies; the base app remains installable without them.
- User selects an already-extracted local Vosk model folder.
- Speech model path is saved locally in speech_settings.json.
- Microphone capture and recognition run on a background thread.
- Partial audio frames are buffered in a bounded queue.
- Finalized transcripts are placed in the chat composer.
- Voice transcription never submits a message automatically.
- No audio is uploaded or sent to a remote service.

## Model and language limitations

The initial integration uses Vosk. The official model catalogue includes a 36 MB small Indian-English model, as well as Hindi and other languages. The catalogue currently does not list a Tamil model. Indian-English recognition accuracy is limited; the model catalogue reports a 49.05 word-error figure on its listed NPTEL Pure evaluation, so expect errors with names, code, and mixed-language speech. Tamil/Tanglish support is not included in this phase.

Download and extract a model from https://alphacephei.com/vosk/models, then choose the extracted model's top-level folder in the app. Model files are separate from the application and must be downloaded once.

## Safety and privacy

- Microphone access starts only after the user clicks the microphone button.
- The user can stop recording using the same button.
- Transcripts are shown in the composer for review; no automatic command execution.
- Audio is processed locally and is not retained as a recording by this module.
- The optional Vosk runtime and model must be installed separately.

## Verification

Unit tests cover model folder validation and transcript parsing. Actual microphone capture and recognition require manual testing on the target Windows PC.
