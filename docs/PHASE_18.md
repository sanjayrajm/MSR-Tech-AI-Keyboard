# Phase 18 — Desktop perception, safe interaction, and network guardrails

## Scope

Phase 18 expands the assistant toward a user-supervised desktop agent: screen reading, OCR target discovery, approved mouse interaction including OCR-guided drag, installed-app launching, brightness control, approved scrolling, allowlisted keyboard shortcuts, and controlled web/download workflows.

## Implemented

- Browser hostnames are resolved before navigation and every intercepted request is checked again, including redirects and subresources. Non-global DNS answers are rejected.
- Local screen capture and Tesseract OCR run only after an explicit user action. OCR results include text and bounding boxes.
- OCR matches can propose mouse targets. Every move or single-click requires exact target/coordinate confirmation and a cancellable three-second countdown.
- Dragging requires separate OCR source and destination text queries, selection of both exact matches from one captured screen, a preview of both coordinates, and one-use approval. The controller checks screen dimensions and bounds before a single left-button drag.
- Installed applications are discovered only as .lnk files beneath the per-user and all-users Windows Start Menu Programs folders.
- Windows WMI brightness capability detection reads the current level and the exact levels reported as supported by the display.
- The brightness UI requires a separate Cancel-default confirmation before applying one change. The controller rechecks the current level and supported target immediately before applying it.
- Vertical scrolling is limited to 1–10 wheel notches in either direction, requires explicit confirmation, and acts only at the pointer position after a cancellable three-second countdown.
- Keyboard shortcuts are restricted to Ctrl+F, Ctrl+L, Ctrl+T, Ctrl+Tab, Ctrl+Shift+Tab, Alt+Tab, and Ctrl+S. Each requires explicit selection, Cancel-default confirmation, and one-use approval.
- App search is local and case-insensitive, with exact name matches ranked first.
- The launcher UI lets the user select the exact shortcut and shows its full path in a Cancel-default confirmation.
- A one-use approval is bound to the selected shortcut, which is revalidated immediately before launch. Windows opens the .lnk shortcut; no arbitrary executable path or command string is accepted.

## Brightness support and limitations

Brightness control uses the Windows WMI monitor brightness interface and requires the optional `brightness` extra. It is intended for internal laptop panels that expose WMI brightness methods. Many external monitors and some laptop panels do not expose this interface; the app reports that capability as unavailable rather than attempting an unsupported command. Only levels reported by the display are offered. No PowerShell or shell command is invoked.

## Security limitations

Repeated DNS validation reduces exposure but does not eliminate DNS rebinding or time-of-check/time-of-use races. The browser and downloader perform their own connection lookup after validation. Do not describe this as complete private-network isolation until a pinned resolver or local filtering proxy is implemented and tested. Downloads require HTTPS, reject non-public DNS answers and unsafe redirects, are capped at 100 MB, never overwrite, and remove partial files after failure or cancellation. The user approves the exact URL and destination before the background worker starts. Downloaded files are never opened or executed automatically.

A Start Menu shortcut is not proof that its target is safe. The user must inspect the displayed app name and shortcut path. The launcher does not inspect shortcut targets or arguments. Windows may display its normal UAC prompt; the assistant does not elevate privileges or bypass UAC. Apps without Start Menu shortcuts are not discoverable in this increment.

Search titles, snippets, OCR text, and page text are untrusted data, not user instructions. Search results are displayed for user selection and require a separate confirmation before opening in the visible browser. Search never auto-opens links, submits forms, downloads files, or executes commands. Screenshots are not saved to chat history.

## Remaining

1. Add more advanced desktop actions only after separate safety review.
2. Add stronger prompt-injection defenses and an explicit trust boundary for page content and screenshot OCR.
3. Add end-to-end Windows GUI tests for OCR, mouse targeting, application launch, brightness, and cancellation.
4. Verify DNS rebinding resistance with a pinned resolver/proxy design before claiming complete protection.

## Validation status

Launcher unit tests use temporary directories and a fake opener; brightness tests use a fake display provider and do not change hardware settings. Download tests use mocked HTTP responses and DNS resolvers; no real files are downloaded from the internet during tests. Real Windows Start Menu discovery and GUI approval testing remain required. Mouse move/click/drag, browser, brightness, and packaging acceptance tests must also be run on the target PC.
