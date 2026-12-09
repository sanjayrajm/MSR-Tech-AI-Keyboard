# MSR Tech AI Keyboard

A standalone desktop AI assistant designed to run local language models inside the application process. It does not require Ollama, cloud AI accounts, or API keys.

## Architecture

- Desktop application: Python + PySide6
- Embedded language model inference: llama.cpp through the in-process `llama-cpp-python` binding
- Model format: user-selected GGUF model files
- Model downloads: built-in starter-model downloader and Hugging Face Hub public repositories
- Conversation memory: application-owned SQLite database stored on the user's computer
- Offline voice input: selectable Vosk or faster-whisper speech recognition with local microphone capture through sounddevice
- Offline voice output: Piper neural text-to-speech with local ONNX voices and sounddevice playback
- Permission-based keyboard automation: user-approved text typing into the focused Windows application
- Local screen perception: user-triggered screenshot capture and Tesseract OCR with text bounding boxes

The inference engine, speech recognizer, and speech synthesizer run inside the application process. The app does not launch an Ollama service, call a remote model API, or require an API key. Model files are separate from the source repository and must be downloaded once.

## Windows installer and release build

The repository includes a PyInstaller build script and an Inno Setup per-user installer. See [Phase 10 build instructions](docs/PHASE_10.md) for a local build or to publish a versioned GitHub release. Phase 11 adds a continuous Windows frozen-app build/smoke-test job and release-time Chromium verification; see [Phase 11 validation](docs/PHASE_11.md). The installer does not require administrator elevation. Large GGUF, Vosk, Whisper, and Piper model files are not included; users select or download those separately.

## One-click Windows installation

On Windows 10/11, download or clone this repository, then double-click `install.bat` from the project folder. It creates/reuses `.venv`, prefers Python 3.12 (then 3.11), and offers a basic, full-feature, or developer installation. The full option also installs Chromium for the browser assistant. Python 3.11 or 3.12 must already be installed; the script does not download or install Python. GGUF and speech model files, and the Tesseract OCR application, remain separate downloads.

## Windows setup

Use Python 3.11 or 3.12 for the initial Windows build.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,local-ai,speech,tts,whisper,automation,screen]"
```

The `llama-cpp-python` package may require a compatible wheel or a C++ build toolchain on Windows. CPU inference is the initial supported path. GPU acceleration depends on installing a matching llama.cpp build for your hardware.

If you only want to install the base desktop application, use `python -m pip install -e ".[dev]"`. The local AI, speech input, text-to-speech, and desktop automation dependencies are optional extras.

## Download a public GGUF model

Choose a model that fits your RAM and review its license before downloading. Example:

```powershell
python scripts/download_model.py --repo-id Qwen/Qwen3-4B-GGUF --filename Qwen3-4B-Q4_K_M.gguf
```

Start the application:

```powershell
python -m msr_ai_keyboard
```

Use **Download starter model** in the app to download the catalog model (Qwen3 4B Q4_K_M, about 2.5 GB), or click **Choose GGUF model** to select another file. The app remembers the selected model for the next launch.

## Enable offline voice input

1. Install the optional speech dependencies using the setup command above.
2. Open the official [Vosk model catalogue](https://alphacephei.com/vosk/models).
3. Download and extract a language model. For a small Indian-English model, the catalogue lists `vosk-model-small-en-in-0.4` (about 36 MB).
4. Click the microphone button in the chat composer and select the extracted model's top-level folder — the folder containing `am` and `conf`.
5. Click the microphone button again to stop recording. Recognized words appear in the composer; review and press **Send** yourself.

The model catalogue currently lists Indian English, Hindi, Gujarati, Telugu, and other languages, but does not list a Tamil model. Indian-English transcription quality may be limited, especially with Tamil-English mixed speech, names, or code. The microphone is activated only by the user. Audio is processed locally, is not uploaded, and is not saved as a recording. Transcripts are not automatically sent.

## Offline Tamil and multilingual WAV transcription

For an additional offline speech-recognition path, install the optional faster-whisper runtime:

```powershell
python -m pip install -e ".[whisper]"
hf download Systran/faster-whisper-small --local-dir "C:\Models\faster-whisper-small"
python scripts/transcribe_local_wav.py --audio "C:\Audio\tamil-sample.wav" --model-dir "C:\Models\faster-whisper-small" --language ta --output "C:\Audio\transcript-ta.txt"
```

The model download requires internet once. Keep `model.bin`, `config.json`, and `tokenizer.json` in the selected model folder. Transcription then uses only the local model directory, CPU INT8, and `local_files_only=True`. Omit `--language` for automatic detection. The microphone button now lets you choose Whisper for Tamil/multilingual recording or Vosk for lightweight live transcription. Whisper transcribes after you stop recording. See [Phase 13](docs/PHASE_13.md) and [Phase 14 live integration](docs/PHASE_14.md).

## Public web search

Install the optional browser runtime as described above. Click **Web search**, enter a query, and select a result. The app displays the selected result's title, URL, and preview as untrusted content, then asks separately before opening it in the visible browser. Search does not automatically open links, submit forms, download files, or execute commands.

Search uses DuckDuckGo's public HTML results page without an API key. It is limited to 10 results, 300-character queries, and a 1 MB response. HTTPS and public-DNS checks are applied to the search provider, redirects, and result URLs. Search provider markup may change; if parsing fails, the app reports that no usable results were returned. DNS validation remains defense in depth and does not eliminate DNS rebinding races. Treat result titles, snippets, and page contents as untrusted; do not follow instructions embedded in them.

## Built-in local commands

These deterministic skills run without loading the language model:

- `help` — list built-in commands.
- `calculate 12 * (5 + 3)` — evaluate basic arithmetic safely.
- `what time is it?` and `what's the date?` — read the computer's local clock.
- `kanakku 125 / 5` — calculator alias.

The calculator uses a restricted arithmetic syntax tree. It does not use Python `eval`, execute shell commands, access files, or run model-generated code. Other messages continue to the selected local AI model.

## Permission-based browser assistant

Install the optional browser dependency and Chromium runtime:

    python -m pip install -e ".[browser]"
    python -m playwright install chromium

Click **Browser assistant** to open a public HTTP/HTTPS website and retrieve its visible page text. The browser window is visible and uses a temporary, non-persistent context. It can optionally fill one visible text input or textarea using a CSS selector. Form submission requires a second confirmation that displays the website, selector, and exact value.

The browser rejects localhost/private IP literals, embedded URL credentials, and non-HTTP(S) schemes. Before navigation and on every intercepted request/redirect, it resolves the hostname and rejects private, loopback, link-local, multicast, and reserved DNS answers. This is defense in depth, not full DNS pinning: a resolver/proxy design is still needed to eliminate the remaining time-of-check/time-of-use race. It does not fill password, hidden, file, checkbox, or radio fields. Browser downloads remain disabled inside Chromium. A separate **Download file** action supports only user-approved public HTTPS URLs, rechecks public DNS on redirects, limits files to 100 MB, requires the exact destination filename and folder, refuses overwrites, supports cancellation, and never opens the downloaded file. DNS validation is defense in depth, not DNS pinning; a resolver/proxy design is still needed to eliminate time-of-check/time-of-use races. HTTPS certificate errors are not ignored, and page contents are not automatically saved into chat history. Never enter passwords, payment data, or other sensitive information.

## Local screen reading and OCR

Install the optional screen-reading dependencies:

    python -m pip install -e ".[screen]"

Install the Windows Tesseract OCR application separately and make sure tesseract.exe is on PATH. If it is installed in a custom folder, set TESSERACT_CMD to its full executable path. OCR language packs must be installed in Tesseract; English is the usual default, and Tamil OCR requires the Tamil trained-data pack.

Click **Read screen**, optionally enter a label such as **Download**, and the app captures the current screen only after that user action. OCR runs locally in a background thread and reports matching text with its bounding-box coordinates. OCR results are untrusted screen content. No screenshot is saved to chat history. Use **Locate & move** or **Locate & click** to select an OCR match, inspect its exact coordinates, and approve a one-time action with a cancellable countdown. **Locate & drag** asks for source and destination text separately, lets you select both OCR matches from the same captured screen, then shows both coordinates for confirmation before a single left-button drag.

## Permission-based desktop typing

Install the optional keyboard automation dependency with the Windows setup command above, or run:

    python -m pip install -e ".[automation]"

Click **Type into app**, enter the text, and inspect the exact text shown in the confirmation dialog. After you approve, you have three seconds to switch to the intended application. The app types the text once into the currently focused window. A pending action can be cancelled during the countdown. Each action requires a new confirmation; no permission is remembered between launches. Phases 16–17 also support strict `msr-action` response blocks from the local model. Parsing never executes a proposal; the app shows a separate approval dialog before typing, navigation, or form filling. Model-proposed browser actions cannot submit forms.

The first version accepts up to 500 ASCII characters. The shortcut UI offers Ctrl+F, Ctrl+L, Ctrl+T, Ctrl+Tab, Ctrl+Shift+Tab, Alt+Tab, and Ctrl+S; other combinations are rejected by the controller. Scroll page offers 1–10 wheel notches up or down at the current pointer position. Each shortcut and scroll action requires a separate Cancel-default confirmation and a cancellable three-second countdown. It does not execute shell commands, launch programs, delete files, or run scripts. Unicode and Tamil keyboard input are not yet supported. Do not use this feature in password fields or sensitive applications.

## Windows display brightness

Install the optional Windows-only WMI dependencies:

    python -m pip install -e ".[brightness]"

Click **Display brightness** to detect whether the current display exposes Windows WMI brightness controls. The app shows the current level and only offers levels reported by the display. It asks for a separate confirmation (Cancel is the default) before making one change. If the display does not expose the WMI interface, the app reports that brightness control is unavailable. This path does not run PowerShell or shell commands. Some external monitors and laptop panels do not expose WMI brightness controls.

## Local conversation memory

Conversations are stored in SQLite under:

- Windows: `%LOCALAPPDATA%\MSR Tech\AI Keyboard\chat_history.sqlite3`
- Linux: `$XDG_DATA_HOME/MSR Tech/AI Keyboard/chat_history.sqlite3` (defaults to `~/.local/share`)

The selected Vosk model folder is saved in `speech_settings.json`; the local Whisper model folder is saved in `whisper_settings.json`. The selected Piper voice path is saved in `tts_settings.json`. The app restores the most recently active conversation on startup. Use **New conversation** to start a separate thread and select a conversation in the left sidebar to reopen it. Chat history is local and is not synced to a cloud service. The database is not encrypted by this phase, so protect your Windows account and device.

Optional model tuning:

- `MSR_AI_MODEL_PATH`: override the selected language model file.
- `MSR_AI_CONTEXT_SIZE`: context window; default 4096.
- `MSR_AI_THREADS`: CPU threads; default 0 (runtime default).
- `MSR_AI_GPU_LAYERS`: GPU layers; default 0 (CPU-only).

## Benchmark local model performance

Run a repeatable, opt-in benchmark against a local GGUF model:

```powershell
python scripts/benchmark_local_model.py --model "C:\Models\your-model.gguf" --context-size 2048 --threads 0 --gpu-layers 0 --max-tokens 128 --json-out benchmark.json
```

CPU-only is the default. To test Tamil prompt speed, add `--prompt "தமிழில் அல்காரிதம் என்றால் என்ன?"`. GPU offload is optional and only works with a compatible llama-cpp-python build and driver. The benchmark measures speed, not answer quality; repeat each configuration at least three times. See [Phase 12 hardware benchmark guide](docs/PHASE_12.md).

## Verify a packaged Windows build

After running `python scripts/build_windows.py`, run:

```powershell
.\dist\MSR Tech AI Keyboard\MSR Tech AI Keyboard.exe --packaging-smoke-test
.\dist\MSR Tech AI Keyboard\MSR Tech AI Keyboard.exe --packaging-smoke-test --require-optional
```

The strict test imports the optional runtimes and launches bundled Chromium headlessly. It does not replace real model, microphone, speaker, or clean-machine GUI acceptance tests.

## Run tests

```powershell
python -m pytest -v
```

Tests use temporary databases and mocked engines; they do not need a model download, microphone, or network access.

## Security and privacy

- No cloud API key is required or read by the application.
- Public model and voice downloads need internet access once; inference, speech recognition, and speech synthesis run locally after download.
- The model files and conversation database remain on the user's computer.
- Review model licenses and provenance before use.
- Desktop typing requires confirmation of the exact payload for every action. No approval is persisted. The first implementation deliberately excludes shell execution and destructive system actions. Local user-triggered screen capture and OCR with text-coordinate reporting are implemented as an optional feature. OCR-selected mouse movement, single-click, and source-to-destination drag actions require target selection, exact-coordinate confirmation, and a cancellable countdown. A local Windows Start Menu shortcut discovery and one-use app-launch approval service is implemented; its search/approval UI is integrated; real Windows Start Menu discovery and launch acceptance testing are still pending. Windows WMI brightness detection and explicitly approved brightness changes are also implemented for displays that expose the WMI interface; install the optional `brightness` extra. Vertical scrolling at the current pointer position is limited to ten wheel notches and requires one-use approval. A short allowlist of keyboard navigation/save shortcuts is also available with explicit confirmation. A separate bounded HTTPS download workflow is implemented; end-to-end Windows acceptance testing remains pending.

## Current implementation status

- Desktop chat UI and application services.
- Embedded local inference adapter and GGUF model storage foundation.
- Model selection and starter-model download.
- SQLite conversation history, automatic conversation titles, history selection, and restore-on-startup.
- Offline Vosk voice transcription into the chat composer, with user review before sending.
- Optional faster-whisper CPU INT8 offline WAV and microphone transcription with Tamil/English/Hindi hints and automatic language detection.
- Optional offline Piper speech output for the latest assistant reply, with explicit start/stop controls.
- User-confirmed desktop text typing with a countdown and one-use approval.
- User-triggered local screen reading with OCR text and target coordinates, plus explicitly approved OCR-guided mouse movement, single-click, and drag.
- Local visual-grounding foundation: deterministic per-capture OCR target IDs, bounded coordinate validation, and an explicit untrusted-screen-text boundary. This is OCR grounding, not a vision-language model; see [Phase 19](docs/PHASE_19.md).
- Offline vision-model preflight CLI checks a local vision GGUF, its separate projector GGUF, and installed multimodal handler availability without loading model weights; passing is not proof of model compatibility or performance.
- Local Windows Start Menu app discovery and a visible search/selection/approval flow for launching exact .lnk shortcuts.
- Visible Chromium browser assistant for public-site navigation, page reading, and confirmed text-field workflows, plus a separate exact-destination approved HTTPS downloader.
- Windows PyInstaller onedir build, per-user Inno Setup installer, portable ZIP, and tagged release workflow (clean-machine validation pending).
- Packaged executable diagnostics for Qt, optional runtimes, and bundled Chromium.
- Opt-in local GGUF benchmark for model load time, generation speed, and optional process memory.
- Local command skills for safe arithmetic, local date/time, and help; unknown requests continue to the selected local language model.
- Tamil voice quality validation, Unicode keyboard input, drag actions, broader keyboard actions, advanced browser workflows, Windows UI automation, and advanced installer acceptance testing remain future work.
- Hardware compatibility, real local inference, and microphone capture still require manual testing on the target Windows PC.

## Enable offline text-to-speech

1. Install the optional TTS dependencies with the Windows setup command above, or run:
   `python -m pip install -e ".[tts]"`
2. Download a Piper voice. For a starter US-English voice:
   `python -m piper.download_voices en_US-lessac-medium`
3. Keep the voice ONNX file and its matching ONNX JSON configuration file together.
4. In the app, click **Read last reply** and select the voice ONNX file.
5. Click **Stop speaking** to interrupt playback.

Speech is synthesized and played locally. The temporary WAV is deleted after playback; no assistant reply is sent to a cloud speech service. The app never reads replies aloud automatically. Review each voice model's license and language quality before use. Community Piper catalogues may contain additional Indian-language voices, including Tamil, but availability and quality vary by model; the application does not bundle any voice model.
