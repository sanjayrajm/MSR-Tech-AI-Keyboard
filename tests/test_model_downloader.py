import sys
from types import SimpleNamespace

from msr_ai_keyboard.models.downloader import download_public_model


def test_public_model_download_uses_app_model_directory(monkeypatch, tmp_path) -> None:
    model = tmp_path / "downloaded.gguf"
    model.write_bytes(b"x" * (1024 * 1024))
    captured = {}

    def fake_download(**kwargs):
        captured.update(kwargs)
        return str(model)

    fake_hub = SimpleNamespace(hf_hub_download=fake_download)
    monkeypatch.setitem(sys.modules, "huggingface_hub", fake_hub)
    monkeypatch.setattr(
        "msr_ai_keyboard.models.downloader.model_directory",
        lambda: tmp_path,
    )

    result = download_public_model("public/model", "downloaded.gguf")

    assert result == model.resolve()
    assert captured["repo_id"] == "public/model"
    assert captured["filename"] == "downloaded.gguf"
    assert captured["local_dir"] == str(tmp_path)
