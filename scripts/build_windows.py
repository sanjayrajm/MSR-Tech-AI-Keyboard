"""Build a Windows onedir bundle with PyInstaller."""
from __future__ import annotations
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
BUILD = ROOT / "build"
APP_NAME = "MSR Tech AI Keyboard"
OPTIONAL_MODULES = ("llama_cpp", "vosk", "faster_whisper", "ctranslate2", "sounddevice", "piper", "pyautogui", "playwright", "pytesseract", "PIL")

def main() -> int:
    if importlib.util.find_spec("PyInstaller") is None:
        print("Install PyInstaller: python -m pip install pyinstaller")
        return 2
    for path in (DIST / APP_NAME, BUILD / APP_NAME):
        if path.exists():
            shutil.rmtree(path)
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--windowed", "--onedir", "--name", APP_NAME,
        "--collect-all", "PySide6", "--paths", str(ROOT), "--distpath", str(DIST),
        "--workpath", str(BUILD), "--specpath", str(BUILD),
    ]
    for module in OPTIONAL_MODULES:
        if importlib.util.find_spec(module) is not None:
            command.extend(["--collect-all", module])
    command.append(str(ROOT / "msr_ai_keyboard" / "__main__.py"))
    subprocess.run(command, cwd=ROOT, check=True)
    executable = DIST / APP_NAME / (APP_NAME + ".exe")
    if not executable.is_file():
        raise SystemExit("PyInstaller did not create " + str(executable))

    if importlib.util.find_spec("playwright") is not None:
        browser_source = Path(
            os.getenv("PLAYWRIGHT_BROWSERS_PATH", str(Path.home() / "AppData" / "Local" / "ms-playwright"))
        )
        if not browser_source.is_dir() or not any(browser_source.iterdir()):
            raise SystemExit(
                "Playwright is installed but Chromium is missing. Run "
                "'python -m playwright install chromium' before packaging."
            )
        browser_target = DIST / APP_NAME / "_internal" / "ms-playwright"
        browser_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(browser_source, browser_target, dirs_exist_ok=True)
        print("Bundled Playwright browsers:", browser_target)

    print("Build complete:", executable)
    print("GGUF, Vosk, Whisper, and Piper model assets are intentionally not bundled.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
