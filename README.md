# MSR Tech AI Keyboard

A standalone desktop AI assistant designed to run local language models inside the application process. It does not require Ollama, cloud AI accounts, or API keys.

## Architecture

- Desktop application: Python + PySide6
- Embedded inference: llama.cpp through the in-process `llama-cpp-python` binding
- Model format: user-selected GGUF model files
- Model downloads: built-in starter-model downloader and Hugging Face Hub public repositories, downloaded directly into the app's model folder
- Conversation state: application-owned memory; local persistence will be added in a later phase
- Voice, keyboard automation, browser automation, and Windows UI automation: separate modules with explicit permission boundaries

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

Choose a model that fits your RAM and review its license before downloading. Example command (check the repository for the exact filename):

```powershell
python scripts/download_model.py --repo-id Qwen/Qwen2.5-3B-Instruct-GGUF --filename qwen2.5-3b-instruct-q4_k_m.gguf
```

Start the application:

```powershell
python -m msr_ai_keyboard
```

Use **Download starter model** in the app to download the curated Qwen2.5 3B GGUF (about 2.1 GB), or click **Choose GGUF model** to select another file. The app remembers the selected model for the next launch. You can optionally override it with `MSR_AI_MODEL_PATH`. Optional tuning:

- `MSR_AI_CONTEXT_SIZE`: context window; default 4096.
- `MSR_AI_THREADS`: CPU threads; default 0 (runtime default).
- `MSR_AI_GPU_LAYERS`: GPU layers; default 0 (CPU-only).

## Run tests

```powershell
python -m pytest -v
```

Tests use mocked engines and do not need a model download or network access.

## Security and privacy

- No cloud API key is required or read by the application.
- Public model downloads need internet access once; inference runs locally after download.
- The model file remains on the user's computer.
- Review model licenses and provenance before use.
- Side-effecting automation must require a clear user confirmation.

## Current implementation status

- Desktop chat UI and command orchestration exist.
- Embedded local inference adapter and GGUF model storage foundation have been added.
- Model selection is available in the desktop UI; a built-in starter-model download button is included.
- A first-run model manager UI, persistent chat database, voice, keyboard automation, browser automation, and installer remain future work.
- Hardware compatibility and real local inference still require testing on the target Windows PC.
