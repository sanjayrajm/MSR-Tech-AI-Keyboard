from pathlib import Path

from msr_ai_keyboard.vision.vision_readiness import (
    MINIMUM_ASSET_BYTES,
    inspect_vision_assets,
)


def make_gguf(path: Path, *, magic=b"GGUF"):
    path.write_bytes(magic + (b"0" * (MINIMUM_ASSET_BYTES - 4)))
    return path


def supported_runtime():
    return True, "test-runtime", ("MTMDChatHandler",)


def unsupported_runtime():
    return False, None, ()


def test_valid_pair_and_runtime_are_only_ready_for_manual_validation(tmp_path):
    model = make_gguf(tmp_path / "model.gguf")
    projector = make_gguf(tmp_path / "mmproj.gguf")

    report = inspect_vision_assets(model, projector, runtime_probe=supported_runtime)

    assert report.ready_for_manual_validation is True
    assert report.runtime_version == "test-runtime"
    assert report.available_handlers == ("MTMDChatHandler",)
    assert any("does not prove" in item for item in report.warnings)


def test_rejects_non_gguf_projector(tmp_path):
    model = make_gguf(tmp_path / "model.gguf")
    projector = make_gguf(tmp_path / "projector.gguf", magic=b"NOPE")

    report = inspect_vision_assets(model, projector, runtime_probe=supported_runtime)

    assert report.ready_for_manual_validation is False
    assert report.projector.gguf_header is False


def test_rejects_missing_asset(tmp_path):
    model = make_gguf(tmp_path / "model.gguf")

    report = inspect_vision_assets(
        model, tmp_path / "missing-mmproj.gguf", runtime_probe=supported_runtime
    )

    assert report.ready_for_manual_validation is False
    assert report.projector.exists is False


def test_requires_distinct_model_and_projector_paths(tmp_path):
    model = make_gguf(tmp_path / "same.gguf")

    report = inspect_vision_assets(model, model, runtime_probe=supported_runtime)

    assert report.ready_for_manual_validation is False
    assert any("separate files" in item for item in report.warnings)


def test_runtime_missing_keeps_assets_as_diagnostic_only(tmp_path):
    model = make_gguf(tmp_path / "model.gguf")
    projector = make_gguf(tmp_path / "mmproj.gguf")

    report = inspect_vision_assets(model, projector, runtime_probe=unsupported_runtime)

    assert report.ready_for_manual_validation is False
    assert report.runtime_available is False


def test_rejects_tiny_files(tmp_path):
    model = tmp_path / "tiny.gguf"
    projector = tmp_path / "mmproj.gguf"
    model.write_bytes(b"GGUF")
    projector.write_bytes(b"GGUF")

    report = inspect_vision_assets(model, projector, runtime_probe=supported_runtime)

    assert report.ready_for_manual_validation is False
    assert report.model.size_bytes == 4
    assert report.model.error is not None
