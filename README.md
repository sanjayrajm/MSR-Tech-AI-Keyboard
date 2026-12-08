# MSR Tech AI Keyboard

A standalone desktop AI assistant designed to run local language models inside the application process. It does not require Ollama, cloud AI accounts, or API keys.

## Architecture

- Desktop application: Python + PySide6
- Embedded inference: llama.cpp through the in-process `llama-cpp-python` binding
- Model format: user-selected GGUF model files
- Model downloads: built-in starter-model downloader and Hugging Face Hub public repositories
- Conversation memory: application-owned SQLite database stored on the user's computer
- Voice, keyboard automation, browser automation, and Windows UI automation: planned modules with explicit permission boundaries

The inference engine is embedded in the application process. The app does not launch an Ollama service, call a remote model API, or require an API key. A model file is still required; model weights are not bundled in the source repository.

## Windows setup

Use Python 3.11 or 3.12 for the initial Windows build.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,local-ai]"
```

The `llama-cpp-python` package may require a compatible wheel or a C++ build toolchain on Windows. CPU inference is the initial supported path. GPU acceleration depends on installing a matching llama.cpp build for your hardware.

## Download a public GGUF model

Choose a model that fits your RAM and review its license before downloading. Example command:

```powershell
python scripts/download_model.py --repo-id Qwen/Qwen3-4B-GGUF --filename Qwen3-4B-Q4_K_M.gguf
```

Start the application:

```powershell
python -m msr_ai_keyboard
```

Use **Download starter model** in the app to download the catalog model (Qwen3 4B Q4_K_M, about 2.5 GB), or click **Choose GGUF model** to select another file. The app remembers the selected model for the next launch.

## Local conversation memory

Conversations are stored in SQLite under:

- Windows: `%LOCALAPPDATA%\MSR Tech\AI Keyboard\chat_history.sqlite3`
- Linux: `$XDG_DATA_HOME/MSR Tech/AI Keyboard/chat_history.sqlite3` (defaults to `~/.local/share`)

The app restores the most recently active conversation on startup. Use **New conversation** to start a separate thread and select a conversation in the left sidebar to reopen it. Chat history is local and is not synced to a cloud service. The database is not encrypted by this phase, so protect your Windows account and device.

Optional model tuning:

- `MSR_AI_MODEL_PATH`: override the selected model file.
- `MSR_AI_CONTEXT_SIZE`: context window; default 4096.
- `MSR_AI_THREADS`: CPU threads; default 0 (runtime default).
- `MSR_AI_GPU_LAYERS`: GPU layers; default 0 (CPU-only).

## Run tests

```powershell
python -m pytest -v
```

Tests use temporary SQLite databases and mocked engines; they do not need a model download or network access.

## Security and privacy

- No cloud API key is required or read by the application.
- Public model downloads need internet access once; inference runs locally after download.
- The model file and conversation database remain on the user's computer.
- Review model licenses and provenance before use.
- Side-effecting automation must require a clear user confirmation.

## Current implementation status

- Desktop chat UI and application services.
- Embedded local inference adapter and GGUF model storage foundation.
- Model selection and starter-model download.
- SQLite conversation history, automatic conversation titles, history selection, and restore-on-startup.
- Voice, speech-to-text, text-to-speech, keyboard automation, browser automation, Windows UI automation, and installer remain future work.
- Hardware compatibility and real local inference still require testing on the target Windows PC.
