# Phase 04 — AI provider integration

## Delivered in this milestone

- Provider-independent `AIProvider` protocol.
- Google Gemini adapter using the official `google-genai` Python SDK.
- Environment-based configuration with `GEMINI_API_KEY` or `GOOGLE_API_KEY`.
- Configurable model through `GEMINI_MODEL`; default is `gemini-3.8-flash`.
- Gemini Interactions API integration using the current Gemini 3.8 Flash model by default.
- Multi-turn conversation history retained in the app process and sent with `store=False`.
- New conversation resets the provider's local history.
- Qt background thread for network requests so the UI remains responsive.
- Safe, user-facing network failure message and structured error event.
- Application startup automatically selects Gemini when an API key is configured; otherwise it remains in local preview mode.
- Mocked provider tests and background-thread tests; no live API key is required to run the test suite.

## Configure on Windows

1. Create an API key in [Google AI Studio](https://aistudio.google.com/app/apikey).
2. In PowerShell, set the key for the current terminal session:

   ```powershell
   $env:GEMINI_API_KEY = "YOUR_API_KEY"
   $env:GEMINI_MODEL = "gemini-3.8-flash"
   ```

3. Install the project and dependencies:

   ```powershell
   python -m pip install -e ".[dev]"
   ```

4. Launch the application:

   ```powershell
   python -m msr_ai_keyboard
   ```

The key is read from the process environment. Do not paste it into source files,
screenshots, Git commits, or chat messages. The repository's `.env.example`
contains variable names only; the application does not automatically load a
local `.env` file.

## Current limitations

- The provider currently uses non-streaming responses; token-by-token streaming is a later enhancement.
- Conversation history is kept in local application memory for the current process; the Gemini request uses `store=False`.
- Chat history is in memory and is not persisted after closing the app.
- API calls require internet access and a valid Gemini API key.
- Model availability, quotas, and pricing depend on the Google AI Studio project.
- Voice input/output and computer-control actions are not enabled by this phase.
- No AI response is generated when the provider is not configured.

## Verification

Run the tests without a live API key:

```powershell
python -m pytest -v
```

The Gemini adapter is tested with a mocked SDK client. A live end-to-end API
check still requires the user to configure their own key and run the app.
