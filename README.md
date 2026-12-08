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

## Proposed technology direction

- Desktop UI: Python + PySide6
- Speech recognition: evaluate Whisper-compatible local and hosted options
- AI orchestration: provider-independent interface around an LLM
- Browser automation: Playwright
- Windows UI automation: evaluate Windows UI Automation support
- Local storage: SQLite
- Tests: pytest

Technology choices will be confirmed before implementation; this document is a starting plan, not a claim that these modules are already implemented.

## Safety principles

- Never store API keys, passwords, or personal credentials in Git.
- Ask before consequential actions such as sending forms, making bookings, purchases, or deleting data.
- Show the user the target and the data to be submitted before final confirmation.
- Keep voice capture visible and user-controlled.

## Current status

Repository setup / Phase 01 planning. No application functionality has been implemented yet.
