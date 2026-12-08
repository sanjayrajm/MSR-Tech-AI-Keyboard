"""Embedded llama.cpp engine wrapper.

This runs inference in-process through llama-cpp-python. It does not start or
connect to Ollama, an HTTP server, or a cloud API.
"""
from pathlib import Path
from typing import Any


class LocalRuntimeUnavailable(RuntimeError):
    """Raised when the embedded inference dependency is not installed."""


class LocalModelError(RuntimeError):
    """Raised when the local model cannot be loaded or used."""


class LocalInferenceEngine:
    """Owns one GGUF model loaded directly into this application's process."""

    def __init__(
        self,
        model_path: str | Path,
        *,
        context_size: int = 4096,
        threads: int | None = None,
        gpu_layers: int = 0,
    ) -> None:
        path = Path(model_path).expanduser().resolve()
        if not path.is_file():
            raise LocalModelError(f"Model file does not exist: {path}")
        if path.suffix.lower() != ".gguf":
            raise LocalModelError("The embedded runtime currently requires a .gguf model.")

        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise LocalRuntimeUnavailable(
                "Embedded local AI is not installed. Install the local-ai extra."
            ) from exc

        try:
            self._model: Any = Llama(
                model_path=str(path),
                n_ctx=context_size,
                n_threads=threads,
                n_gpu_layers=gpu_layers,
                verbose=False,
            )
        except Exception as exc:
            raise LocalModelError(
                "The local model could not be loaded. Check the model file and available RAM."
            ) from exc

    def chat(self, messages: list[dict[str, str]], *, max_tokens: int = 1024) -> str:
        try:
            result = self._model.create_chat_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7,
            )
            text = result["choices"][0]["message"]["content"]
        except Exception as exc:
            raise LocalModelError("Local inference failed.") from exc
        if not isinstance(text, str) or not text.strip():
            raise LocalModelError("The local model returned an empty response.")
        return text.strip()
