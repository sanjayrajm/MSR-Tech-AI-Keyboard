# Phase 16 — User-approved model action proposals

## Goal
Allow the local language model to suggest a narrowly scoped desktop action while keeping execution under direct user control.

## Supported proposal format
The local model may include exactly one marked block in its response:

```msr-action
{"action":"type_text","text":"Hello from MSR AI"}
```

The visible assistant explanation is retained separately from the action block. Only the exact `type_text` action with a string payload is supported. The existing desktop controller enforces its 500-character ASCII limit.

## Approval and execution flow
1. The UI parses the marked block as untrusted data.
2. Parsing validates the exact JSON shape and creates a one-use approval object. Parsing never calls the keyboard backend.
3. The UI shows the exact text in a separate warning dialog. Cancel is the default.
4. Only after the user chooses Yes does the UI schedule the existing three-second target-app handoff.
5. The user can cancel during the countdown. The existing controller consumes the approval once and types only into the currently focused app.

## Rejections
- Invalid JSON or extra/missing keys
- More than one proposal in a response
- Unsupported actions such as shell execution or arbitrary Python
- Non-string, empty, non-ASCII, or over-limit text
- A proposal while another keyboard action is pending or running

No arbitrary tool-call execution, shell access, program launching, filesystem operations, or automatic browser submissions are introduced.

## Try it
Ask the local model to prepare a short message and request that it offer the text as a desktop typing action. If it returns the marked format, review the exact text and approve or cancel. The model may not produce the format consistently until a future model-prompt integration phase; the normal chat path continues to work.

## Validation status
Unit tests cover the parser's strict format and rejection cases. A Windows CI run and real UI approval/cancellation test are still required. This phase does not add Tamil keyboard input; the existing controller remains ASCII-only.
