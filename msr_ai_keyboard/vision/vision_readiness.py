"""Non-invasive checks for local multimodal GGUF assets and runtime support.

This diagnostic does not load model weights, capture the desktop, access the network,
or claim that a model/projector pair is semantically compatible.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import importlib
from pathlib import Path
from typing import Callable


GGUF_MAGIC = b"GGUF"
MINIMUM_ASSET_BYTES = 1024 * 1024
KNOWN_MULTIMODAL_HANDLERS = (
    "MTMDChatHandler",
    "Qwen25VLChatHandler",
    "Qwen2VLChatHandler",
    "Llava15ChatHandler",
    "Llava16ChatHandler",
    "MiniCPMv26ChatHandler",
    "MoondreamChatHandler",
)


@dataclass(frozen=True, slots=True)
class AssetCheck:
    path: str
    exists: bool
    size_bytes: int
    gguf_header: bool
    error: str | None = None


@dataclass(frozen=True, slots=True)
class VisionReadinessReport:
    model: AssetCheck
    projector: AssetCheck
    runtime_available: bool
    runtime_version: str | None
    available_handlers: tuple[str, ...]
    ready_for_manual_validation: bool
    warnings: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def _check_asset(path: str | Path) -> AssetCheck:
    candidate = Path(path).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
        if not resolved.is_file():
            return AssetCheck(str(resolved), False, 0, False, "Path is not a file.")
        size = resolved.stat().st_size
        with resolved.open("rb") as stream:
            header = stream.read(4)
        if size < MINIMUM_ASSET_BYTES:
            return AssetCheck(str(resolved), True, size, header == GGUF_MAGIC,
                              "File is smaller than the 1 MiB sanity threshold.")
        if header != GGUF_MAGIC:
            return AssetCheck(str(resolved), True, size, False,
                              "File does not have the GGUF magic header.")
        return AssetCheck(str(resolved), True, size, True)
    except OSError as exc:
        return AssetCheck(str(candidate), False, 0, False, str(exc))


def probe_multimodal_runtime() -> tuple[bool, str | None, tuple[str, ...]]:
    """Check installed llama-cpp-python imports without constructing a model."""
    try:
        package = importlib.import_module("llama_cpp")
        formats = importlib.import_module("llama_cpp.llama_chat_format")
    except Exception:
        return False, None, ()
    handlers = tuple(
        name for name in KNOWN_MULTIMODAL_HANDLERS if hasattr(formats, name)
    )
    version = getattr(package, "__version__", None)
    return hasattr(package, "Llama") and bool(handlers), (
        str(version) if version is not None else None
    ), handlers


def inspect_vision_assets(
    model_path: str | Path,
    projector_path: str | Path,
    *,
    runtime_probe: Callable[[], tuple[bool, str | None, tuple[str, ...]]] = probe_multimodal_runtime,
) -> VisionReadinessReport:
    """Inspect local model/projector files and multimodal Python API availability."""
    model = _check_asset(model_path)
    projector = _check_asset(projector_path)
    warnings: list[str] = []

    if model.exists and projector.exists and model.path == projector.path:
        warnings.append("The model and projector paths must refer to separate files.")
    if model.error:
        warnings.append(f"Model asset: {model.error}")
    if projector.error:
        warnings.append(f"Projector asset: {projector.error}")

    runtime_ok, version, handlers = runtime_probe()
    if not runtime_ok:
        warnings.append(
            "A recognized llama-cpp-python multimodal handler was not detected. "
            "Install or build a compatible local runtime before attempting inference."
        )

    distinct_files = model.exists and projector.exists and model.path != projector.path
    assets_valid = (
        model.error is None
        and projector.error is None
        and model.gguf_header
        and projector.gguf_header
    )
    return VisionReadinessReport(
        model=model,
        projector=projector,
        runtime_available=runtime_ok,
        runtime_version=version,
        available_handlers=handlers,
        ready_for_manual_validation=bool(distinct_files and assets_valid and runtime_ok),
        warnings=tuple(warnings) + (
            "This is a file/API preflight only; it does not prove architecture, "
            "projector pairing, GPU support, memory fit, or successful image inference.",
        ),
    )
