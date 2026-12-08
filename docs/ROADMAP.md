# Development Roadmap

## Phase 01 — Architecture and repository setup
- [x] Create repository overview
- [x] Add development roadmap
- [x] Ignore local environments, secrets, databases, and build artifacts
- [ ] Confirm supported Windows version and Python version
- [ ] Confirm module boundaries and dependency policy
- [ ] Define coding, testing, and release conventions

## Phase 02 — Desktop frontend
- [x] Build the PySide6 application shell
- [x] Add chat workspace, conversation sidebar, and welcome state
- [x] Add message composer with Enter-to-send and Send button
- [x] Render user messages locally without pretending an AI service is connected
- [x] Add UI-independent message model and unit tests
- [x] Add desktop UI smoke tests
- [x] Add Windows GitHub Actions CI for Python 3.11 and 3.12
- [ ] Run manual GUI acceptance check on a Windows machine

## Phase 03 — Backend application services
- [x] Define typed command and response contracts
- [x] Add provider-independent service interfaces
- [x] Connect the desktop UI to a local application service
- [x] Add error handling and structured logging

## Phase 04 — Standalone local AI runtime
- [x] Remove cloud API key requirement from the base application
- [x] Define provider-independent AI interface
- [x] Add in-process llama.cpp GGUF inference adapter (no Ollama server)
- [x] Add per-user local model storage and GGUF validation
- [x] Add public GGUF model download utility
- [x] Add in-app GGUF file picker and background model loading
- [x] Add one-click starter GGUF download
- [x] Remember selected model between launches
- [x] Connect local model provider to the desktop chat
- [ ] Build and test embedded inference dependency on Windows
- [ ] Verify a real local response on target hardware
- [ ] Expand model catalog and add download progress/cancel controls

## Phase 05 — Local conversation memory
- [x] Add SQLite conversation and message schema
- [x] Store user and assistant messages locally
- [x] Generate conversation titles from the first user message
- [x] Restore the latest conversation on startup
- [x] Load conversations from the sidebar
- [x] Create separate conversations with New conversation
- [x] Add database persistence and validation tests
- [ ] Add rename and delete controls to the conversation UI
- [ ] Add configurable history/context limits for model prompts
- [ ] Add optional local database encryption strategy

## Phase 06 — Offline voice input
- [x] Add optional Vosk and sounddevice dependencies
- [x] Add local speech-model folder selection and persistence
- [x] Capture microphone audio in a background thread
- [x] Transcribe speech locally and insert text into the composer
- [x] Require the user to review and press Send; never auto-submit voice transcripts
- [x] Add model validation and transcript parsing tests
- [ ] Test real microphone capture on Windows
- [ ] Evaluate additional multilingual/Tamil speech models

## Phase 07 — Local text-to-speech
- [x] Add optional Piper ONNX runtime adapter
- [x] Validate ONNX voice model and adjacent JSON configuration
- [x] Persist selected local voice model path
- [x] Synthesize WAV audio in a background Qt worker
- [x] Stream audio to the local output device
- [x] Add explicit Speak/Stop control for the latest assistant reply
- [x] Add unit tests for model validation and local engine integration
- [ ] Test real audio playback and voice quality on Windows
- [ ] Evaluate and document Tamil voice model quality and licensing

## Phase 08 — Permission-based desktop keyboard automation
- [x] Add a local keyboard controller with explicit one-use approval objects
- [x] Add allowlisted key and common shortcut validation
- [x] Add a 500-character ASCII typing limit
- [x] Add exact-payload confirmation and three-second target-app handoff
- [x] Add cancellation during the pre-action countdown
- [x] Execute approved typing in a background Qt worker
- [x] Add tests with a fake keyboard backend
- [ ] Test focus handoff and typing on a Windows desktop
- [ ] Design and test Unicode/Tamil keyboard input
- [ ] Add more actions only after individual permission and safety reviews

## Phase 09 — Permission-based browser automation
- [x] Add an optional Playwright browser runtime (no cloud browser service)
- [x] Open public HTTP/HTTPS pages in a visible isolated Chromium context
- [x] Retrieve page title and visible body text with a size limit
- [x] Fill one visible text input or textarea using an explicit CSS selector
- [x] Require a separate exact-payload confirmation before form submission
- [x] Reject unsafe URL schemes, embedded credentials, localhost, and private IP literals
- [x] Disable browser downloads and do not ignore HTTPS certificate errors
- [x] Add background Qt worker and browser assistant UI
- [x] Add URL/workflow validation tests
- [ ] Test Chromium installation, navigation, and harmless forms on Windows
- [ ] Add robust per-request DNS/IP protections and more browser controls

## Phase 10 — Windows packaging and release pipeline
- [x] Add PyInstaller onedir build script with optional runtime collection
- [x] Add per-user Inno Setup installer without administrator elevation
- [x] Add tagged/manual GitHub Actions release workflow
- [x] Configure release workflow to publish portable ZIP and SHA-256 checksums
- [x] Preserve per-user settings, models, and conversation history on uninstall
- [ ] Verify native llama.cpp, Qt, Vosk, Piper, and Playwright libraries in packaged Windows build
- [ ] Run clean Windows 10/11 x64 install, upgrade, launch, and uninstall acceptance tests
- [ ] Publish first validated signed release and review dependency notices


## Phase 11 — Windows release validation
- [x] Add command-line diagnostics for packaged application runtime imports
- [x] Add strict checks for all optional native/runtime dependencies
- [x] Verify bundled Chromium can launch headlessly in strict mode
- [x] Run tests and syntax checks in the release workflow before packaging
- [x] Bundle Playwright Chromium binaries in the Windows onedir output
- [x] Run the frozen executable smoke test before creating the installer
- [ ] Validate a clean Windows 10/11 installation without Python
- [ ] Test real GGUF inference, microphone, TTS, keyboard, and browser workflows
- [ ] Verify upgrade/uninstall preserves user data and review dependency notices


## Phase 12 — Local hardware benchmark and tuning
- [x] Add opt-in GGUF model load and generation benchmark
- [x] Report load time, generation time, token counts, and tokens per second
- [x] Record context, CPU thread mode, and requested GPU layers
- [x] Support custom English/Tamil/Tanglish test prompts without storing prompt text in reports
- [x] Report process RSS when psutil is already installed
- [ ] Collect three or more benchmark runs on the target Windows PC
- [ ] Validate GPU offload with a compatible native llama.cpp build
- [ ] Evaluate Tamil/Tanglish quality and real microphone/TTS workflows
- [ ] Publish tested hardware profiles based on measured results


## Phase 13 — Offline Tamil and multilingual speech foundation
- [x] Add optional faster-whisper local CPU INT8 transcription engine
- [x] Require an extracted local model directory and enforce local-only loading
- [x] Support Tamil/English language hints and automatic language detection
- [x] Add bounded WAV validation and offline transcription CLI
- [x] Add unit tests for local model validation and Tamil transcription flow
- [ ] Integrate selectable Whisper/Vosk engines into the live microphone UI
- [ ] Measure Tamil transcription quality, latency, and RAM on target Windows hardware
- [ ] Evaluate locally available Tamil Piper voices and licensing
- [ ] Test Tanglish/code-switching and noisy microphone samples


## Phase 14 — Live multilingual voice integration
- [x] Add selectable Whisper or Vosk microphone workflows
- [x] Persist the selected local Whisper model directory
- [x] Add Tamil, English, Hindi, and automatic language selection
- [x] Capture microphone audio in a background Qt worker and transcribe after stop
- [x] Insert transcripts into the composer for user review; never auto-send
- [x] Include faster-whisper and CTranslate2 in Windows packaging diagnostics/build collection
- [ ] Validate microphone capture and Whisper transcription on target Windows hardware
- [ ] Benchmark model load time, transcription latency, and memory usage
- [ ] Test Tamil/Tanglish code-switching and noisy-room audio samples


## Phase 15 — Local assistant skills and safe intent routing
- [x] Add deterministic local command routing before LLM inference
- [x] Add help, local date/time, and basic arithmetic skills
- [x] Implement calculator with an allowlisted AST grammar; no eval or shell execution
- [x] Route unknown messages to the selected local model as before
- [x] Add unit tests for arithmetic, unsafe input rejection, and intent fallback
- [x] Parse a strict, marked model-proposed keyboard typing action without executing it
- [x] Display exact proposed text in a separate approval dialog before execution
- [x] Reuse one-use keyboard approval, three-second handoff, and cancellation controls
- [ ] Add approved browser action proposals with URL/DNS protections and separate form-submit consent
- [ ] Add conversation-aware memory retrieval with user-visible controls
- [ ] Evaluate Tamil/Tanglish intent phrasing using real user examples


## Phase 16 — User-approved model action proposals
- [x] Add a strict `msr-action` JSON block parser for the limited `type_text` action
- [x] Reject malformed JSON, extra fields, unsupported action names, non-ASCII text, and multiple proposals
- [x] Never execute a proposal while parsing or rendering the assistant response
- [x] Show the exact proposed text in a separate confirmation dialog; default to Cancel
- [x] Reuse the existing one-use approval object, three-second target-app handoff, and cancellation flow
- [x] Add explicit approval for model-proposed public URL navigation
- [x] Add explicit approval for model-proposed visible text-field filling
- [x] Keep model-proposed form submission unsupported; manual workflow retains its separate confirmation
- [ ] Add robust DNS/IP protections before expanding browser proposal capabilities
- [ ] Add model prompt guidance and end-to-end GUI tests on Windows
- [ ] Verify Windows CI and test the full approval/cancellation flow on target hardware


## Phase 17 — User-approved browser action proposals
- [x] Extend the strict action parser with `open_url` and `fill_field` schemas
- [x] Reuse existing browser URL/workflow validation and the isolated visible browser worker
- [x] Show exact URL, selector, and fill value in a Cancel-default approval dialog
- [x] Keep model-proposed form submission unsupported
- [x] Test valid proposals, malformed schemas, unsafe URL literals, and invalid form fields
- [ ] Add DNS resolution/rebinding defenses before claiming private-network protection for hostnames
- [ ] Test navigation and harmless form-fill approval/cancellation in the Windows GUI
- [x] Add local-model prompt guidance for explicit intent and untrusted external content
- [ ] Add end-to-end UI tests


## Phase 18 — Desktop perception, safe interaction, and network guardrails
- [x] Resolve browser destination hostnames before navigation and reject private, loopback, link-local, multicast, and reserved DNS answers
- [x] Re-check every browser request, including redirects and subresources, through the Playwright route guard
- [x] Add tests for public DNS, private IPv4/IPv6, mixed DNS answers, and resolution failures
- [x] Add local screen capture and OCR with visible user-triggered screen-reading controls
- [x] Add tests for OCR line grouping, confidence filtering, bounds validation, and text matching
- [x] Map OCR text and bounding boxes to proposed mouse targets; show matching target coordinates without clicking
- [x] Add one-use, user-approved mouse move and single-click actions from OCR-selected targets
- [x] Add OCR-guided drag between separately selected source and destination targets with exact-coordinate approval
- [x] Add bounded, approved vertical scrolling at the current pointer position
- [x] Add a small explicit allowlist of navigation and save keyboard shortcuts
- [x] Add local Start Menu .lnk discovery, search, and one-use launch approval service
- [x] Add visible application search, exact shortcut selection, and Cancel-default launch confirmation
- [x] Add Windows WMI brightness capability detection and supported-level reporting
- [x] Add exact-level selection and Cancel-default one-use brightness approval
- [x] Add exact-URL and exact-destination approved HTTPS downloads, with public-DNS/redirect checks, 100 MB cap, cancellation, and no overwrite
- [x] Add public web search with untrusted result parsing, safe URL filtering, and explicit user selection/approval before opening
- [ ] Strengthen prompt-injection defenses for page content and screenshot OCR; never treat page instructions as user commands
- [ ] Add end-to-end Windows tests for screen reading, click targeting, app launch, brightness, and download flows
- [ ] Verify DNS rebinding resistance with a pinned resolver/proxy design before claiming complete protection


## Phase 19 — Local visual grounding foundation
- [x] Convert OCR boxes into deterministic frame-local target IDs
- [x] Validate screen bounds and cap the target catalog at 80 entries
- [x] Serialize OCR evidence as JSON with an explicit untrusted-content boundary
- [x] Show target IDs and coordinates in the local screen-reading UI
- [x] Add a non-invasive local vision GGUF and mmproj asset preflight with multimodal API detection
- [ ] Select and validate a compatible offline vision-language model/runtime; do not treat text-only GGUF models as vision models
- [ ] Add optional local image inference with hardware-aware memory checks
- [ ] Keep model descriptions advisory and require separate user approval for every desktop action
- [ ] Add Windows GUI tests for DPI scaling, multi-monitor layouts, stale screenshots, and cancellation
