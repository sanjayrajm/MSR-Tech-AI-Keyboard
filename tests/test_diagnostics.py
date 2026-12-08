import importlib

from msr_ai_keyboard.diagnostics import run_packaging_smoke_test


def test_packaging_smoke_test_reports_required_imports(monkeypatch):
    def fake_import(name):
        if name in {"PySide6.QtCore", "PySide6.QtWidgets"}:
            return object()
        raise ImportError("optional dependency absent")

    monkeypatch.setattr(importlib, "import_module", fake_import)
    code, result = run_packaging_smoke_test()

    assert code == 0
    assert result["ok"] is True
    assert result["required"] == {
        "PySide6.QtCore": "ok",
        "PySide6.QtWidgets": "ok",
    }
    assert result["optional"]["llama_cpp"].startswith("unavailable:")


def test_packaging_smoke_test_can_require_optional_imports(monkeypatch):
    def fake_import(name):
        if name in {"PySide6.QtCore", "PySide6.QtWidgets"}:
            return object()
        raise ImportError("not installed")

    monkeypatch.setattr(importlib, "import_module", fake_import)
    code, result = run_packaging_smoke_test(require_optional=True)

    assert code == 1
    assert result["ok"] is False


def test_packaging_smoke_test_fails_when_qt_import_fails(monkeypatch):
    def fake_import(name):
        if name == "PySide6.QtCore":
            raise ImportError("Qt runtime missing")
        return object()

    monkeypatch.setattr(importlib, "import_module", fake_import)
    code, result = run_packaging_smoke_test()

    assert code == 1
    assert result["ok"] is False
    assert "FAILED:" in result["required"]["PySide6.QtCore"]
