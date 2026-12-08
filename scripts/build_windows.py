"""Build a Windows onedir bundle with PyInstaller."""
from __future__ import annotations
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
BUILD = ROOT / "build"
APP_NAME = "MSR Tech AI Keyboard"
OPTIONAL_MODULES = ("llama_cpp", "vosk", "sounddevice", "piper", "pyautogui", "playwright")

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
    print("Build complete:", executable)
    print("GGUF, Vosk, and Piper model assets are intentionally not bundled.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
