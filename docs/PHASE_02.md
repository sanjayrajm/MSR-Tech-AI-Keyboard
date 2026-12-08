# Phase 02 — Desktop frontend

## Delivered in this milestone

- PySide6 desktop application entry point and main window.
- Dark, high-contrast chat workspace with MSR Tech branding.
- Conversation sidebar and New conversation action.
- Message composer with Enter-to-send and clickable Send action.
- Local user-message rendering; no network or AI response is fabricated.
- Disabled microphone control with a Phase 5 explanation.
- UI-independent message model with UTC timestamps and validation.
- Unit tests for message creation and blank-message rejection.
- UI smoke tests for window startup, message sending, and starting a new conversation.
- GitHub Actions workflow configured to run tests on Windows with Python 3.11 and 3.12.

## Run on Windows

1. Install Python 3.11 or 3.12.
2. Open a terminal in the repository root.
3. Create and activate a virtual environment:

   powershell: py -m venv .venv
   powershell: .\\.venv\\Scripts\\Activate.ps1

4. Install the project and development dependencies: python -m pip install -e ".[dev]"
5. Launch the desktop app: python -m msr_ai_keyboard
6. Run tests: python -m pytest

## Scope and limitations

This phase is a frontend milestone only. Messages remain in memory and are not persisted. There is no LLM/API connection, speech recognition, text-to-speech, system-wide typing, browser automation, or Windows UI automation yet. The microphone control is intentionally disabled until the voice-input phase. No form submission or computer action is performed by this UI.

## Verification status

The automated tests and Windows CI workflow have been committed. The workflow is enabled, but a successful Windows CI run has not yet been confirmed. A manual GUI acceptance check on a Windows machine is also still required. Do not treat Phase 2 as fully verified until both checks are complete.

## Acceptance checks

- The application opens as a resizable desktop window.
- A user can type a non-empty message and see it in the conversation.
- Enter and the Send button use the same send handler.
- New conversation clears the in-memory conversation and restores the welcome message.
- Blank messages are ignored and the core message model rejects blank content.
- Automated UI tests verify startup, message send, and new conversation behavior.
