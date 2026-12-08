# Phase 04 — Standalone local AI runtime

## Architecture decision

The application uses an embedded llama.cpp runtime through the `llama-cpp-python`
binding. Inference runs inside the MSR Tech AI Keyboard process. The application
does not use Ollama, does not start an external model server, and does not call a
cloud AI API.

## Implemented foundation

- Provider-independent AI interface.
- In-process GGUF inference adapter.
- Local model directory, GGUF validation, and remembered model selection.
- In-app GGUF file picker and background model loading so the window stays responsive.
- Public Hugging Face GGUF download utility.
- Curated starter-model catalog entry with a verified public Qwen2.5 3B Q4_K_M file.
- In-app starter-model download button with a background download worker.
- Environment-based local model selection and runtime tuning.
- No API key is required or read by the application.
- Tests for local model path validation.

## Windows setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,local-ai]"
python scripts/download_model.py --repo-id Qwen/Qwen2.5-3B-Instruct-GGUF --filename qwen2.5-3b-instruct-q4_k_m.gguf
$env:MSR_AI_MODEL_PATH = "FULL_PATH_TO_DOWNLOADED_GGUF"
python -m msr_ai_keyboard
```

Confirm the exact model filename in the selected public repository before downloading.
Choose a quantized model that fits available system memory. Model weights are not
stored in Git.

## Not yet complete

- Expand the in-app model catalog beyond the starter model and add download progress/cancel controls.
- Verified model catalog with licenses and hardware requirements.
- GPU backend selection and hardware-specific builds.
- Persistent local conversation history.
- Voice, keyboard automation, browser automation, and Windows UI automation.
- Windows installer and offline dependency packaging.
- End-to-end testing on the target PC.

This phase establishes the local runtime foundation; it is not yet a finished
offline installer. The first real inference test must be performed with a model
file on the target computer.
