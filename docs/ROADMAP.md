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
- [x] Add disabled microphone placeholder with Phase 5 explanation
- [x] Add UI-independent message model and unit tests
- [x] Add desktop UI smoke tests
- [x] Add Windows GitHub Actions CI for Python 3.11 and 3.12
- [x] Document Windows setup, run commands, and current limitations
- [ ] Confirm Windows CI test run passes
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
- [x] Add one-click starter GGUF download from the public model catalog
- [x] Remember selected model between launches
- [x] Connect local model provider to the desktop chat
- [x] Add local runtime setup guidance and architecture documentation
- [x] Add tests for local model validation and provider role mapping
- [ ] Build and test the embedded inference dependency on Windows
- [ ] Download a compatible GGUF model and verify a real local response
- [ ] Expand model catalog and add download progress/cancel controls

## Later phases
See the full module sequence in the root README. Each phase must have tests and documentation before integration.
