"""Explicitly approved, bounded downloads from public HTTPS URLs."""
from __future__ import annotations

from pathlib import Path
import os
import threading
import urllib.error
import urllib.request

from msr_ai_keyboard.browser.controller import validate_public_destination


DEFAULT_MAX_BYTES = 100 * 1024 * 1024
CHUNK_SIZE = 64 * 1024


class DownloadError(RuntimeError):
    """Raised when a requested download cannot safely complete."""


class DownloadCancelled(DownloadError):
    """Raised when the user cancels a download."""


def validate_download_request(url: str, destination: str | Path) -> tuple[str, Path]:
    candidate = url.strip()
    if not candidate.lower().startswith("https://"):
        raise ValueError("Downloads are limited to HTTPS URLs.")
    try:
        validate_public_destination(candidate)
    except ValueError as exc:
        raise ValueError(f"Download URL rejected: {exc}") from exc

    target = Path(destination).expanduser()
    if not target.name or target.name in {".", ".."}:
        raise ValueError("Choose an exact destination filename.")
    if target.name != str(target.name):
        raise ValueError("The destination filename is invalid.")
    parent = target.parent.resolve()
    if not parent.is_dir():
        raise ValueError("The destination folder must already exist.")
    target = parent / target.name
    if target.exists() or target.is_symlink():
        raise FileExistsError("The destination already exists. Choose a new filename; overwrite is disabled.")
    return candidate, target


class _PublicHTTPSRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_redirections = 5
    max_repeats = 2

    def __init__(self, resolver=None):
        super().__init__()
        self._resolver = resolver

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            if not newurl.lower().startswith("https://"):
                raise ValueError("Redirects must remain on HTTPS.")
            validate_public_destination(newurl, self._resolver)
        except ValueError as exc:
            raise DownloadError(f"Unsafe download redirect rejected: {exc}") from exc
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_file(
    url: str,
    destination: str | Path,
    *,
    resolver=None,
    cancel_event: threading.Event | None = None,
    progress_callback=None,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> Path:
    """Download one HTTPS resource to a new file without ever overwriting.

    The chosen destination is never inferred from Content-Disposition. The
    caller must display and obtain approval for the exact path before calling.
    """
    if type(max_bytes) is not int or not 1 <= max_bytes <= DEFAULT_MAX_BYTES:
        raise ValueError(f"max_bytes must be between 1 and {DEFAULT_MAX_BYTES}.")
    safe_url, target = validate_download_request(url, destination)
    if target.exists() or target.is_symlink():
        raise FileExistsError("The destination already exists. Overwrite is disabled.")

    handler = _PublicHTTPSRedirectHandler(resolver)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), handler)
    request = urllib.request.Request(
        safe_url,
        headers={"User-Agent": "MSR-Tech-AI-Keyboard/1.0", "Accept": "*/*"},
        method="GET",
    )
    created = False
    completed = False
    received = 0
    try:
        with opener.open(request, timeout=20) as response:
            final_url = response.geturl()
            if not final_url.lower().startswith("https://"):
                raise DownloadError("The final download URL must use HTTPS.")
            validate_public_destination(final_url, resolver)
            status = getattr(response, "status", 200)
            if status != 200:
                raise DownloadError(f"Server returned HTTP {status}; only HTTP 200 is accepted.")
            declared = response.headers.get("Content-Length")
            if declared:
                try:
                    declared_size = int(declared)
                except ValueError as exc:
                    raise DownloadError("The server returned an invalid Content-Length.") from exc
                if declared_size < 0 or declared_size > max_bytes:
                    raise DownloadError(f"File exceeds the {max_bytes // (1024 * 1024)} MB download limit.")

            with target.open("xb") as output:
                created = True
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise DownloadCancelled("Download cancelled by the user.")
                    chunk = response.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > max_bytes:
                        raise DownloadError(
                            f"File exceeded the {max_bytes // (1024 * 1024)} MB download limit."
                        )
                    output.write(chunk)
                    if progress_callback is not None:
                        progress_callback(received, int(declared) if declared and declared.isdigit() else None)
                output.flush()
                os.fsync(output.fileno())
        if received == 0:
            raise DownloadError("The server returned an empty file.")
        if cancel_event is not None and cancel_event.is_set():
            raise DownloadCancelled("Download cancelled by the user.")
        completed = True
        return target
    except DownloadError:
        raise
    except (OSError, urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise DownloadError(f"Download failed: {exc}") from exc
    finally:
        if created and not completed:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
