# Phase 02 — Desktop frontend

## Delivered in this milestone

- PySide6 desktop application entry point and main window.
- Dark, high-contrast chat workspace with MSR Tech branding.
- Conversation sidebar and New conversation action.
- Message composer with Enter-to-send and clickable Send action.
- Local user-message rendering; no network or AI response is fabricated.
- Disabled microphone control with a Phase 4 explanation.
- UI-independent message model with UTC timestamps and validation.
- Unit tests for message creation and blank-message rejection.

## Run on Windows

1. Install Python 3.10 or newer.
2. Open a terminal in the repository root.
3. Create and activate a virtual environment:

   powershell: py -m venv .venv
   powershell: .\\.venv\\Scripts\\Activate.ps1

4. Install dependencies: python -m pip install -r requirements.txt
5. Launch the desktop app: python -m msr_ai_keyboard
6. Run tests: python -m pip install pytest, then python -m pytest

## Scope and limitations

This phase is a frontend milestone only. Messages remain in memory and are not persisted. There is no LLM/API connection, speech recognition, text-to-speech, system-wide typing, browser automation, or Windows UI automation yet. The microphone control is intentionally disabled until the voice-input phase. No form submission or computer action is performed by this UI.

## Acceptance checks

- The application opens as a resizable desktop window.
- A user can type a non-empty message and see it in the conversation.
- Enter and the Send button use the same send handler.
- New conversation clears the in-memory conversation and restores the welcome message.
- Blank messages are ignored and the core message model rejects blank content.
