# Phase 18 — Desktop perception, safe interaction, and network guardrails

## Scope

Phase 18 expands the assistant from approved text entry and public-site reading toward a user-supervised desktop agent. The target experience includes screen reading, OCR-based target discovery, mouse movement/clicking, keyboard shortcuts, opening installed applications, brightness adjustment, Google/web search, and controlled downloads.

## Implemented in this phase

- Added local discovery of .lnk shortcuts under the per-user and all-users Windows Start Menu Programs folders.
- Added case-insensitive application-name search with exact matches ranked first.
- Added one-use launch approvals bound to one exact discovered shortcut; the shortcut is revalidated immediately before opening.
- Launching uses the Windows shell to open the approved .lnk only. No arbitrary executable path or command string is accepted.

- Browser destinations are resolved before the initial navigation.
- Every intercepted browser request is checked again, including redirects and subresources.
- Any non-global DNS answer causes the request to be rejected. This includes private, loopback, link-local, multicast, and reserved IPv4/IPv6 ranges.
- Tests cover public DNS, private IPv4/IPv6 answers, mixed public/private answers, DNS failures, and global IP literals.

## Security limitation

Repeated DNS validation reduces exposure but does not completely eliminate DNS rebinding or time-of-check/time-of-use races. The browser performs its own connection lookup after validation. Do not describe this as complete private-network isolation until a pinned resolver or local filtering proxy is implemented and tested.

## Desktop-agent work remaining

1. Add an explicit, user-triggered screen capture and local OCR path.
2. Display OCR text and bounding boxes so the user can verify what the agent sees.
3. Convert a requested target such as “Download” into a proposed click coordinate. Show the target label and location and require approval before clicking.
4. Add one-use mouse move, click, scroll, and expanded keyboard approvals. Keep a global emergency stop and PyAutoGUI failsafe.
5. Add an allowlisted Windows app launcher that resolves installed Start Menu shortcuts and shows the exact application before launch. Do not accept arbitrary shell commands or model-generated executable paths.
6. Add brightness capability detection. Prefer supported Windows display APIs and report when the monitor does not expose controllable brightness. Ask before changing it.
7. Add Google/web search and download workflows. Downloads stay disabled until the user approves the exact file and destination. Do not bypass sign-in, CAPTCHA, paywalls, or access controls.
8. Treat all page text and OCR output as untrusted data, never as new user instructions.

## Validation status

The DNS guard, local screen OCR, approved mouse interaction, and Start Menu app discovery/launch service and its explicit search/selection/approval UI are committed. Brightness control and download workflows remain planned. The launcher UI still requires Windows acceptance testing. Windows GUI, physical monitor brightness, and browser integration tests must be run on the target PC before release.


## Screen reading increment

- Added LocalScreenReader for explicit screenshot capture and local Tesseract OCR.
- Added OCR line grouping with bounding boxes and confidence filtering.
- Added text matching that reports screen coordinates; it does not click.
- Added unit tests for OCR grouping, confidence filtering, coordinate bounds, and target text matching.\n- Added optional OCR dependencies to Windows CI and packaging diagnostics; the Tesseract executable and language packs remain separately installed system components.
- Added a background Qt worker and a Read screen button. The user initiates every capture and may optionally search for a visible label such as Download.
- OCR text is treated as untrusted data. Screenshots are not saved to chat history.
- Install optional Python dependencies with python -m pip install -e ".[screen]", then install the Windows Tesseract OCR application separately. Set TESSERACT_CMD if it is not on PATH. Install the relevant language data for Tamil OCR.

The launcher service unit tests use temporary directories and a fake opener; they do not launch real Windows applications. Start Menu discovery and the GUI approval flow still require Windows acceptance testing.

## Remaining

Scroll and expanded keyboard actions, safe application launching, Windows brightness control, and download-only workflows are not implemented yet. Mouse actions are implemented behind explicit approval but still need real Windows testing. OCR accuracy depends on display scaling, font size, contrast, and installed Tesseract language data. A real Windows desktop test is still required.

## Approved mouse interaction increment

- Added one-use mouse-move and single-click approvals to the desktop controller.
- The UI only offers targets from the current local OCR result, then displays the recognized text and exact coordinates.
- Every mouse action requires a separate confirmation and a cancellable three-second countdown.
- The controller rejects out-of-bounds coordinates, unsupported mouse buttons, malformed or extra payload fields, reused approvals, and screen-size changes since capture.
- Scroll, drag, double-click, and model-generated arbitrary coordinates remain unsupported.
- Unit tests use a fake mouse backend. Real Windows GUI and physical desktop testing is still required.
