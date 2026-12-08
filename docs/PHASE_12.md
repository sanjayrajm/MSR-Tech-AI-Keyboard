# Phase 12 — Local hardware benchmark and tuning

## Added
- An opt-in benchmark that loads a user-selected GGUF model in-process through llama.cpp.
- Reports model file size, model load time, generation duration, prompt/completion token counts, and tokens per second.
- Records the requested context size, CPU thread mode, GPU layer count, and CPU/GPU-offload mode.
- Supports a custom prompt so users can compare English, Tamil, or Tanglish responses; this measures speed, not translation or language quality.
- Includes process resident memory when the optional psutil package is already installed; otherwise reports null.
- CPU-only is the default. GPU offload must be explicitly requested and depends on a compatible llama-cpp-python build and driver.

## Run on Windows

Install the local AI extra:

    python -m pip install -e ".[local-ai]"

Run a conservative CPU benchmark first:

    python scripts/benchmark_local_model.py --model "C:\Models\your-model.gguf" --context-size 2048 --threads 0 --gpu-layers 0 --max-tokens 128 --json-out cpu-benchmark.json

Try another context size only after the first run succeeds:

    python scripts/benchmark_local_model.py --model "C:\Models\your-model.gguf" --context-size 4096 --threads 0 --gpu-layers 0 --max-tokens 128 --json-out cpu-4096.json

If and only if your installed llama-cpp-python build supports GPU acceleration, compare a small offload request:

    python scripts/benchmark_local_model.py --model "C:\Models\your-model.gguf" --context-size 2048 --threads 0 --gpu-layers 8 --max-tokens 128 --json-out gpu-8-layers.json

For a Tamil prompt, add:

    --prompt "தமிழில் அல்காரிதம் என்றால் என்ன? இரண்டு வாக்கியங்களில் விளக்கவும்."

Run each benchmark when the machine is idle, use the same model and prompt for comparisons, and repeat each configuration at least three times. Compare median tokens/second rather than a single run. Close other memory-heavy apps. Do not assume GPU mode works just because a GPU is present.

## Interpretation
- Lower model load time is better for startup experience.
- Higher tokens/second means faster generation for that tested prompt/model/configuration.
- Higher context size consumes more memory; increase it only when needed.
- GPU layers greater than zero request offload; they do not guarantee that the installed runtime supports it.
- Process memory is reported only when psutil is installed and is a point-in-time sample after generation.
- The benchmark does not change application settings, run in the background, upload prompts, or send telemetry.

## Remaining manual validation
- Run CPU benchmark on the target Windows computer and save the JSON report.
- Repeat three times for each configuration and compare medians.
- Confirm real GPU offload only if the native runtime supports it.
- Test long conversations and memory pressure with the intended model.
- Evaluate Tamil/Tanglish quality separately from speed, including transcription and voice output.
- Document tested model, quantization, Windows version, driver/runtime, and benchmark reports before recommending a hardware profile.
