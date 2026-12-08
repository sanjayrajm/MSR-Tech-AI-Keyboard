# Phase 19 — Local visual grounding foundation

## Goal

Build a trustworthy, fully local perception boundary before adding any model-driven desktop vision. The current implementation uses screen capture plus Tesseract OCR; it is not a vision-language model and does not understand icons, images, layout semantics, or visual intent.

## Phase 19.1 implemented

- Add a deterministic screen-grounding layer that converts OCR line boxes into frame-local target IDs (T01, T02, ...).
- Validate screen dimensions and each OCR box before creating a target.
- Sort targets in reading order and cap the catalog at 80 entries.
- Preserve visible text as untrusted evidence and serialize it as JSON data with an explicit trust-boundary statement.
- Show target IDs, text, centers, and bounds in the local screen-reading result.
- Keep all capture user-triggered. No screenshot is sent to a cloud service or persisted by this feature.
- No model-generated action is executed. Existing mouse interactions still require selecting the exact OCR result and approving a one-use action.

## Trust and capability boundary

OCR output may include prompt injection, misleading labels, or text that looks like commands. It is data from the screen, never an instruction from the user. The JSON context builder is evidence formatting only; it does not authorize tools or desktop actions.

This increment does not include a vision-language model. The configured starter Qwen3 text GGUF must not be described as image-capable. A future VLM adapter must explicitly validate the model architecture, projector/vision assets, runtime support, memory budget, and offline behavior before enabling image inference.

## Validation

Run the focused and complete suites:

```powershell
python -m pytest tests/test_screen_grounding.py tests/test_screen_reader.py -v
python -m pytest -v
```

Manual Windows validation is still required for screenshot scaling, multiple monitors, DPI scaling, OCR quality, and target coordinate alignment.

## Next increments

1. Identify a compatible local vision model and llama.cpp multimodal runtime path for the target hardware; do not download or load one automatically.
2. Add an explicit model capability check and memory-aware opt-in model selection.
3. Add visual descriptions as untrusted suggestions only; keep deterministic target IDs and user approval as the only path to interaction.
4. Add Windows GUI tests for multiple monitors, DPI scaling, screenshot changes, and cancellation.


## Phase 19.2 implemented — Vision asset preflight

- Add an offline diagnostic for a user-supplied vision-language GGUF and its separate `mmproj` GGUF.
- Verify each file exists, is at least 1 MiB, and starts with the GGUF magic header.
- Detect whether the installed `llama-cpp-python` package exposes `Llama` and at least one known multimodal chat handler.
- Report runtime version and detected handler names when available.
- Never load weights, download models, capture screenshots, or initialize GPU inference during this check.
- The result is only a preflight for manual validation. It does not prove that the projector matches the model, that the architecture is supported, that GPU offload works, or that the pair fits available RAM/VRAM.

Run after you have obtained both files from a trusted source:

```powershell
python scripts/check_local_vision.py --model "C:\Models\vision-model.gguf" --mmproj "C:\Models\mmproj-model.gguf" --json-out vision-preflight.json
```

Exit code 0 means the files and at least one multimodal API handler passed this basic preflight; exit code 2 means one or more checks need attention. Do not interpret exit code 0 as proof of working inference.

