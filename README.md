# MSR Tech AI Keyboard

A Windows desktop AI assistant that combines voice input, natural-language command understanding, keyboard text insertion, Windows application control, and browser automation.

## Development approach

Build and verify one module at a time. Keep modules separated, document interfaces, and integrate only after each module has a working test.

## Planned modules

1. Project architecture and development environment
2. Windows desktop frontend (chat-style interface)
3. Backend application services and command orchestration
4. Voice input (Tamil, English, and Tanglish speech recognition)
5. Voice output (text-to-speech)
6. AI command understanding and planning
7. System-wide keyboard and text insertion engine
8. Windows application and UI automation
9. Browser search and navigation automation
10. Website form assistance with user review and explicit submit confirmation
11. Local conversation and preference storage
12. Permissions, privacy, and security
13. Unit, integration, and end-to-end testing
14. Windows packaging and installer

## Technology direction

- Desktop UI: Python + PySide6
- Speech recognition: evaluate Whisper-compatible local and hosted options
- AI orchestration: provider-independent interface around an LLM
- Browser automation: Playwright
- Windows UI automation: evaluate Windows UI Automation support
- Local storage: SQLite
- Tests: pytest

## Run the desktop app with Gemini AI

Requirements: Python 3.10 or newer and Windows (the UI is also suitable for development on other desktop platforms with Qt).

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
$env:GEMINI_API_KEY = "YOUR_API_KEY"
python -m msr_ai_keyboard
```

Run tests with:

```powershell
python -m pytest
```

See [docs/PHASE_04.md](docs/PHASE_04.md) for Gemini configuration and current limitations. The API key is read from the GEMINI_API_KEY environment variable (or GOOGLE_API_KEY); never commit a real key.

## Safety principles

- Never store API keys, passwords, or personal credentials in Git.
- Ask before consequential actions such as sending forms, making bookings, purchases, or deleting data.
- Show the user the target and the data to be submitted before final confirmation.
- Keep voice capture visible and user-controlled.

## Current status

- Phase 01: repository architecture and development setup committed.
- Phase 02: PySide6 desktop shell and chat interface committed.
- Phase 03: command contracts, local orchestration, error handling, and structured logging committed.
- Phase 04: Gemini provider integration and background chat requests committed; live API verification is pending.
- Not implemented yet: speech recognition, text-to-speech, system-wide typing, browser automation, and Windows UI automation.
