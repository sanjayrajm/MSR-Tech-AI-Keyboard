import threading

import pytest

from msr_ai_keyboard.downloads.controller import (
    DEFAULT_MAX_BYTES,
    DownloadCancelled,
    DownloadError,
    download_file,
    validate_download_request,
)


def dns_answer(address):
    return (2, 1, 6, "", (address, 443))


def public_resolver(host, port, type):
    return [dns_answer("93.184.216.34")]


def test_download_request_requires_https(tmp_path):
    with pytest.raises(ValueError, match="HTTPS"):
        validate_download_request("http://example.com/file.zip", tmp_path / "file.zip")


def test_download_request_rejects_existing_destination(tmp_path):
    target = tmp_path / "existing.bin"
    target.write_bytes(b"keep")
    with pytest.raises(FileExistsError, match="overwrite is disabled"):
        validate_download_request("https://example.com/file.bin", target, public_resolver)


def test_download_request_rejects_private_dns(tmp_path):
    def resolver(host, port, type):
        return [dns_answer("192.168.1.10")]
    with pytest.raises(ValueError, match="private"):
        validate_download_request("https://example.com/file.bin", tmp_path / "file.bin", resolver)


def test_download_rejects_size_limit_before_writing(tmp_path, monkeypatch):
    import msr_ai_keyboard.downloads.controller as module

    class Response:
        status = 200
        headers = {"Content-Length": str(DEFAULT_MAX_BYTES + 1)}
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def geturl(self): return "https://example.com/file.bin"

    class Opener:
        def open(self, *args, **kwargs): return Response()

    monkeypatch.setattr(module.urllib.request, "build_opener", lambda *args: Opener())
    with pytest.raises(DownloadError, match=r"(?i)download.*limit"):
        download_file(
            "https://example.com/file.bin", tmp_path / "file.bin",
            resolver=public_resolver,
        )
    assert not (tmp_path / "file.bin").exists()


def test_download_streams_to_exact_user_destination(tmp_path, monkeypatch):
    import io
    import msr_ai_keyboard.downloads.controller as module

    class Response:
        status = 200
        headers = {"Content-Length": "11"}
        def __init__(self): self.stream = io.BytesIO(b"hello world")
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def geturl(self): return "https://example.com/other-name.exe"
        def read(self, size): return self.stream.read(size)

    class Opener:
        def open(self, *args, **kwargs): return Response()

    monkeypatch.setattr(module.urllib.request, "build_opener", lambda *args: Opener())
    target = tmp_path / "my-approved-name.bin"
    result = download_file(
        "https://example.com/file", target, resolver=public_resolver,
    )
    assert result == target
    assert target.read_bytes() == b"hello world"


def test_download_cancellation_removes_partial_file(tmp_path, monkeypatch):
    import io
    import msr_ai_keyboard.downloads.controller as module

    cancel = threading.Event()
    class Response:
        status = 200
        headers = {"Content-Length": "100000"}
        def __init__(self): self.calls = 0
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def geturl(self): return "https://example.com/file"
        def read(self, size):
            self.calls += 1
            if self.calls == 1:
                cancel.set()
                return b"x" * 20
            return b""
    class Opener:
        def open(self, *args, **kwargs): return Response()

    monkeypatch.setattr(module.urllib.request, "build_opener", lambda *args: Opener())
    target = tmp_path / "cancelled.bin"
    with pytest.raises(DownloadCancelled):
        download_file(
            "https://example.com/file", target, resolver=public_resolver,
            cancel_event=cancel,
        )
    assert not target.exists()


@pytest.mark.parametrize("size", [0, -1, DEFAULT_MAX_BYTES + 1, True])
def test_download_limit_must_be_bounded_integer(tmp_path, size):
    with pytest.raises(ValueError, match="max_bytes"):
        download_file("https://example.com/file", tmp_path / "file", max_bytes=size)


def test_redirect_handler_rejects_http_downgrade():
    from msr_ai_keyboard.downloads.controller import _PublicHTTPSRedirectHandler
    handler = _PublicHTTPSRedirectHandler(public_resolver)
    request = __import__("urllib.request", fromlist=["Request"]).Request(
        "https://example.com/start"
    )
    with pytest.raises(DownloadError, match="remain on HTTPS"):
        handler.redirect_request(
            request, None, 302, "Found", {}, "http://example.com/unsafe"
        )


def test_redirect_handler_rejects_private_redirect():
    from msr_ai_keyboard.downloads.controller import _PublicHTTPSRedirectHandler
    def private_resolver(host, port, type):
        return [dns_answer("10.0.0.5")]
    handler = _PublicHTTPSRedirectHandler(private_resolver)
    request = __import__("urllib.request", fromlist=["Request"]).Request(
        "https://example.com/start"
    )
    with pytest.raises(DownloadError, match="Unsafe download redirect"):
        handler.redirect_request(
            request, None, 302, "Found", {}, "https://internal.example/file"
        )


def test_stream_limit_cleans_partial_file(tmp_path, monkeypatch):
    import io
    import msr_ai_keyboard.downloads.controller as module

    class Response:
        status = 200
        headers = {"Content-Length": "10"}
        def __init__(self): self.stream = io.BytesIO(b"0123456789")
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def geturl(self): return "https://example.com/file"
        def read(self, size): return self.stream.read(size)

    class Opener:
        def open(self, *args, **kwargs): return Response()

    monkeypatch.setattr(module.urllib.request, "build_opener", lambda *args: Opener())
    target = tmp_path / "too-large.bin"
    with pytest.raises(DownloadError, match="exceeded"):
        download_file(
            "https://example.com/file", target, resolver=public_resolver,
            max_bytes=5,
        )
    assert not target.exists()
