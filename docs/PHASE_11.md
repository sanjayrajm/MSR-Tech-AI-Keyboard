# Phase 11 — Windows release validation

## Added
- A command-line packaging smoke test that imports Qt and every optional runtime.
- Strict mode that fails if llama.cpp, Vosk, sounddevice, Piper, PyAutoGUI, or Playwright cannot import.
- Strict smoke test launches bundled Chromium headlessly to verify the browser binary is usable.
- Windows CI now runs a dedicated full-dependency frozen-app build and smoke-test job on pushes and pull requests.
- The release workflow also runs the test suite and syntax checks before packaging.
- Release workflow installs Chromium, packages its browser binaries with the app, and runs the frozen executable smoke test before creating an installer or release.

## Smoke test locally

After building the onedir application:

    $app = ".\dist\MSR Tech AI Keyboard\MSR Tech AI Keyboard.exe"
    & $app --packaging-smoke-test
    & $app --packaging-smoke-test --require-optional

The strict command expects every optional runtime and bundled Chromium to be present.

## Remaining manual acceptance
A passing CI smoke test proves imports and Chromium startup, not full feature behavior. Before calling the app release-ready, test on a clean Windows 10/11 x64 machine:
- Launch and close the GUI without Python installed.
- Load a real GGUF model and generate a response.
- Record microphone audio and verify the transcript.
- Synthesize and play a Piper voice.
- Type harmless text into Notepad after explicit approval.
- Open a public site and inspect text; fill a harmless test form and verify submission requires the second confirmation.
- Install over an older version and verify settings/history remain.
- Uninstall and verify user model files and chat history remain.

Do not publish a stable release until those checks and third-party license notices have been reviewed. Model files are not part of the installer.
