# Phase 15 — Local assistant skills and safe intent routing

## Added
- A deterministic local intent router runs before language-model inference.
- Built-in commands:
  - `help` / `commands`: list supported local skills.
  - `calculate 12 * (5 + 3)` or `calc ...`: safe arithmetic.
  - `kanakku 125 / 5`: calculator alias.
  - `what time is it?`: computer's local time.
  - `what's the date?`: computer's local date.
- Unknown requests continue to the selected local GGUF model; existing chat persistence is unchanged.
- Arithmetic is parsed with Python's AST and a strict operator allowlist. The implementation never calls `eval` or `exec`, and rejects names, function calls, attributes, booleans, unsupported syntax, huge numbers, and excessive exponents.

## Try it
Start the desktop app and send any of these messages:

    help
    calculate 12 * (5 + 3)
    kanakku 125 / 5
    what time is it?
    what's the date?

These built-in commands do not need a GGUF model to be loaded. All other natural-language questions still need the local model.

## Safety boundaries
- The calculator handles arithmetic only; it is not a general-purpose Python interpreter.
- No shell commands, file operations, network calls, or arbitrary model-generated tool calls are performed.
- Existing keyboard and browser automation continue to require their own explicit confirmation flows.
- Local date/time is read from the computer's system clock and timezone.

## Validation
Unit tests cover supported arithmetic, malformed and unsafe expressions, local date/time formatting with a fixed test clock, and fallback of unknown messages to the language model. A Windows CI run and actual desktop test are still required before calling this phase verified on the user's PC.

## Next
The next safe integration step is a user-visible approval layer that can turn a model-suggested action into an existing keyboard or browser workflow without allowing the model to execute arbitrary commands.
