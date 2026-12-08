"""Download a public GGUF model into the application's local model directory.

Example:
  python scripts/download_model.py --repo-id Qwen/Qwen2.5-3B-Instruct-GGUF --filename qwen2.5-3b-instruct-q4_k_m.gguf

The repository and filename are user-selected. This script does not require a
Hugging Face token for public repositories.
"""
import argparse

from msr_ai_keyboard.models.storage import model_directory


def main() -> int:
    parser = argparse.ArgumentParser(description="Download a public GGUF model for MSR Tech AI Keyboard.")
    parser.add_argument("--repo-id", required=True, help="Public Hugging Face repository ID")
    parser.add_argument("--filename", required=True, help="Exact GGUF filename inside the repository")
    args = parser.parse_args()

    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        parser.error("Install model download support with: python -m pip install -e '.[local-ai]'")

    destination = model_directory()
    print(f"Downloading into: {destination}")
    downloaded = hf_hub_download(
        repo_id=args.repo_id,
        filename=args.filename,
        local_dir=str(destination),
    )
    print(f"Model ready: {downloaded}")
    print("Set MSR_AI_MODEL_PATH to this file path before launching the application.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
