"""Repeatable, opt-in benchmark for a local GGUF model."""
from __future__ import annotations

from pathlib import Path
from time import perf_counter
from typing import Any, Callable
import os


class BenchmarkError(RuntimeError):
    """Raised when the local benchmark cannot run."""


def benchmark_model(
    model_path: str | Path,
    *,
    context_size: int = 2048,
    threads: int = 0,
    gpu_layers: int = 0,
    max_tokens: int = 128,
    prompt: str = "Explain what an algorithm is in two short sentences.",
    model_factory: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    path = Path(model_path).expanduser().resolve()
    if not path.is_file() or path.suffix.lower() != ".gguf":
        raise BenchmarkError("Select an existing .gguf model file.")
    if context_size < 512 or context_size > 32768:
        raise BenchmarkError("Context size must be between 512 and 32768.")
    if threads < 0 or threads > 256:
        raise BenchmarkError("Threads must be between 0 (automatic) and 256.")
    if gpu_layers < 0 or gpu_layers > 999:
        raise BenchmarkError("GPU layers must be between 0 and 999.")
    if max_tokens < 1 or max_tokens > 2048:
        raise BenchmarkError("Maximum output tokens must be between 1 and 2048.")
    if not prompt.strip() or len(prompt) > 4000:
        raise BenchmarkError("Prompt must contain 1 to 4000 characters.")

    if model_factory is None:
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise BenchmarkError(
                "Embedded inference is unavailable. Install the local-ai extra."
            ) from exc
        model_factory = Llama

    started = perf_counter()
    try:
        model = model_factory(
            model_path=str(path),
            n_ctx=context_size,
            n_threads=threads or None,
            n_gpu_layers=gpu_layers,
            verbose=False,
        )
    except Exception as exc:
        raise BenchmarkError(
            "Model load failed. Try a smaller quantized model or reduce context size."
        ) from exc
    load_seconds = perf_counter() - started

    started = perf_counter()
    try:
        response = model.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.0,
        )
    except Exception as exc:
        raise BenchmarkError("The benchmark prompt failed during local inference.") from exc
    generation_seconds = perf_counter() - started

    usage = response.get("usage", {}) if isinstance(response, dict) else {}
    completion_tokens = int(usage.get("completion_tokens", 0) or 0)
    prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
    if completion_tokens <= 0:
        choices = response.get("choices", []) if isinstance(response, dict) else []
        text = ""
        if choices:
            text = str(choices[0].get("message", {}).get("content", "") or "")
        completion_tokens = len(text.split())
    if completion_tokens <= 0 or generation_seconds <= 0:
        raise BenchmarkError("The model returned no measurable output tokens.")

    result: dict[str, Any] = {
        "model_file": path.name,
        "model_size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "context_size": context_size,
        "threads_requested": threads,
        "threads_mode": "automatic" if threads == 0 else "manual",
        "gpu_layers": gpu_layers,
        "max_tokens": max_tokens,
        "load_seconds": round(load_seconds, 3),
        "generation_seconds": round(generation_seconds, 3),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "tokens_per_second": round(completion_tokens / generation_seconds, 2),
        "mode": "CPU" if gpu_layers == 0 else "GPU offload requested",
    }
    try:
        import psutil
        result["process_rss_mb"] = round(
            psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 2
        )
    except ImportError:
        result["process_rss_mb"] = None
    return result
