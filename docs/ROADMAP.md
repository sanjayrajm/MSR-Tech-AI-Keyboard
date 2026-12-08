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

## Phase 04 — AI provider integration
- [x] Define provider-independent AI interface
- [x] Add Google Gemini provider adapter
- [x] Load API key and model from environment variables
- [x] Connect Gemini replies to the desktop chat
- [x] Run network requests outside the UI thread
- [x] Add mocked provider and background-thread tests
- [ ] Verify a live Gemini API request with a user-owned API key

## Later phases
See the full module sequence in the root README. Each phase must have tests and documentation before integration.
