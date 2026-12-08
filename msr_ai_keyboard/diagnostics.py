"""Runtime checks for packaged Windows builds."""
from __future__ import annotations

import importlib
import os
from pathlib import Path
import sys
from typing import Any


REQUIRED_MODULES = ("PySide6.QtCore", "PySide6.QtWidgets")
OPTIONAL_MODULES = (
    "llama_cpp",
    "vosk",
    "faster_whisper",
    "ctranslate2",
    "sounddevice",
    "piper",
    "pyautogui",
    "playwright",
    "pytesseract",
    "PIL",
)


def run_packaging_smoke_test(*, require_optional: bool = False) -> tuple[int, dict[str, Any]]:
    """Import packaged dependencies and return an exit code plus structured results."""
    results: dict[str, Any] = {"required": {}, "optional": {}, "ok": True}
    for module_name in REQUIRED_MODULES:
        try:
            importlib.import_module(module_name)
            results["required"][module_name] = "ok"
        except Exception as exc:
            results["required"][module_name] = f"FAILED: {type(exc).__name__}: {exc}"
            results["ok"] = False

    for module_name in OPTIONAL_MODULES:
        try:
            importlib.import_module(module_name)
            results["optional"][module_name] = "ok"
        except Exception as exc:
            results["optional"][module_name] = f"unavailable: {type(exc).__name__}: {exc}"
            if require_optional:
                results["ok"] = False

    if require_optional and results["optional"].get("playwright") == "ok":
        try:
            if getattr(sys, "frozen", False):
                bundled_browsers = Path(sys._MEIPASS) / "ms-playwright"
                if bundled_browsers.is_dir():
                    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(bundled_browsers)
            from playwright.sync_api import sync_playwright

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                browser.close()
            results["optional"]["chromium"] = "launch ok"
        except Exception as exc:
            results["optional"]["chromium"] = (
                f"FAILED: {type(exc).__name__}: {exc}"
            )
            results["ok"] = False

    return (0 if results["ok"] else 1), results
