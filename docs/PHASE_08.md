# Phase 08 — Permission-based desktop automation

## Scope in this phase
- The desktop UI exposes user-supplied ASCII text typing into the currently focused application.
- The controller and tests also define a restricted allowlist of navigation/editing keys and common shortcuts for later UI integration.
- Require a visible confirmation for the exact payload before execution.
- Run the approved action in a background Qt worker.
- Keep approval one-use; no persistent automation permission is stored.

## Safety boundaries
- No shell, PowerShell, command prompt, process launch, file deletion, registry editing, or arbitrary script execution.
- No unattended or hidden keystrokes.
- Text is limited to 500 ASCII characters per action.
- Unicode/Tamil typing is not supported in this first keyboard backend. A future Windows Unicode input method must be designed and tested separately.
- The UI displays the exact text in the confirmation dialog and provides a three-second handoff after approval so the user can focus the intended target application. PyAutoGUI's fail-safe remains enabled: moving the mouse to the upper-left corner can abort an in-progress action. Do not use this feature in password fields or other sensitive input areas.

## Install
    python -m pip install -e ".[automation]"

The PyAutoGUI dependency is imported lazily and only when an approved action is executed. Unit tests use a fake keyboard backend and do not send real keystrokes.

## Validation still required
Test on a Windows desktop with a harmless text editor, confirm that the countdown and foreground focus handoff behave as expected, and verify the emergency stop behavior before expanding the action set.
