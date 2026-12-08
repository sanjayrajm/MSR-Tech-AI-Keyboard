# Phase 03 — Backend services and command orchestration

## Delivered in this milestone

- Typed `CommandRequest` and `CommandResponse` contracts.
- Input normalization, request IDs, timezone-aware timestamps, and validation.
- Provider-independent `CommandHandler` protocol.
- Injectable `CommandOrchestrator` that dispatches to the first matching handler.
- Explicit `not_configured` response when no handler is available.
- Connect the desktop chat input to the local command orchestrator.
- Display the service result in the conversation without claiming an AI response or executing an action.
- UI integration test for the explicit not-configured response.
- Unit tests for contracts, dispatch, safe defaults, and request-ID consistency.

## Safety and current limitations

This is the orchestration foundation, not a connected AI backend. No LLM provider,
voice recognition, speech output, keyboard insertion, browser automation, or
Windows system control is implemented in this milestone. The default orchestrator
does not execute actions. Future handlers that cause side effects must add a
separate user-confirmation boundary before execution.

## Verification

Run from the repository root:

```powershell
python -m pip install -e ".[dev]"
python -m pytest -v
```

Windows CI and manual desktop acceptance checks from Phase 2 remain pending
until their results are confirmed.
