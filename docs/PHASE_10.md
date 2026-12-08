# Phase 10 — Windows packaging and release pipeline

## Included
- PyInstaller onedir build script that discovers optional runtimes installed in the build environment.
- Inno Setup per-user installer; no administrator permission is requested.
- GitHub Actions release workflow triggered by a v* tag or manually.
- Portable ZIP, installer EXE, and SHA-256 checksum manifest.
- User data remains under %LOCALAPPDATA%\MSR Tech\AI Keyboard; uninstall does not remove model files, settings, or conversation history.

## Build locally on Windows

Use 64-bit Python 3.12 in a clean virtual environment:

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install -e ".[local-ai,speech,tts,automation,browser]"
    python -m pip install "pyinstaller>=6.10"
    python scripts/build_windows.py

The application bundle is written to dist\MSR Tech AI Keyboard. Install Inno Setup 6 and compile:

    $env:MSR_APP_VERSION = "0.1.0"
    $iscc = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"
    & $iscc "/DAppVersion=$env:MSR_APP_VERSION" "installer\msr-tech-ai-keyboard.iss"

The installer is written to dist\installer.

## Publish a GitHub release

    git tag v0.1.0
    git push origin v0.1.0

The release workflow builds on Windows, creates a per-user installer and portable ZIP, and publishes SHA-256 checksums. Ordinary commits to main do not publish a release.

## Packaging boundaries
- GGUF language models, Vosk model directories, and Piper ONNX voices are not bundled; they are large, separately licensed assets selected or downloaded by the user.
- The release workflow installs all optional Python extras. llama-cpp-python Windows wheel/build compatibility must be verified by the release job; if its native dependency cannot be built, the release must not be described as a complete AI-enabled bundle.
- The application is built as an onedir bundle rather than a single-file executable to simplify native Qt and inference library loading.
- User data is not removed on uninstall.

## Required release acceptance checks
- Install on a clean Windows 10/11 x64 account without Python installed.
- Launch the app and verify first-run model setup.
- Verify a local GGUF model loads and produces a response.
- Verify Vosk microphone input and Piper playback where optional runtimes are installed.
- Verify keyboard confirmation and browser navigation/form safeguards.
- Verify upgrade preserves conversation history; verify uninstall preserves user data.
- Review licenses/notices for every native and Python dependency before public distribution.

A successful PyInstaller build alone is not proof that every optional native feature works on a clean machine. The first tagged release remains a validation candidate until clean-machine checks are complete.
