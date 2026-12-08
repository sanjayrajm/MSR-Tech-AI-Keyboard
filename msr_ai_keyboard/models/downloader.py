"""Download public GGUF model files into the app-managed model folder."""
from pathlib import Path

from msr_ai_keyboard.models.storage import model_directory, validate_gguf


class ModelDownloadUnavailable(RuntimeError):
    """Raised when the optional model download dependency is unavailable."""


def download_public_model(repo_id: str, filename: str) -> Path:
    if not repo_id.strip() or not filename.strip() or not filename.lower().endswith(".gguf"):
        raise ValueError("A repository ID and exact GGUF filename are required.")
    try:
        from huggingface_hub import hf_hub_download
    except ImportError as exc:
        raise ModelDownloadUnavailable(
            "Model downloading is not installed. Install the local-ai dependencies first."
        ) from exc

    downloaded = hf_hub_download(
        repo_id=repo_id,
        filename=filename,
        local_dir=str(model_directory()),
    )
    return validate_gguf(downloaded)
