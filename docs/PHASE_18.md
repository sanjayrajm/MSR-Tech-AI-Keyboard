# Phase 18 — Desktop perception, safe interaction, and network guardrails

## Scope

Phase 18 expands the assistant toward a user-supervised desktop agent: screen reading, OCR target discovery, approved mouse interaction, installed-app launching, brightness control, and controlled web/download workflows.

## Implemented

- Browser hostnames are resolved before navigation and every intercepted request is checked again, including redirects and subresources. Non-global DNS answers are rejected.
- Local screen capture and Tesseract OCR run only after an explicit user action. OCR results include text and bounding boxes.
- OCR matches can propose mouse targets. Every move or single-click requires exact target/coordinate confirmation and a cancellable three-second countdown.
- Installed applications are discovered only as .lnk files beneath the per-user and all-users Windows Start Menu Programs folders.
- App search is local and case-insensitive, with exact name matches ranked first.
- The launcher UI lets the user select the exact shortcut and shows its full path in a Cancel-default confirmation.
- A one-use approval is bound to the selected shortcut, which is revalidated immediately before launch. Windows opens the .lnk shortcut; no arbitrary executable path or command string is accepted.

## Security limitations

Repeated DNS validation reduces exposure but does not eliminate DNS rebinding or time-of-check/time-of-use races. The browser performs its own connection lookup after validation. Do not describe this as complete private-network isolation until a pinned resolver or local filtering proxy is implemented and tested.

A Start Menu shortcut is not proof that its target is safe. The user must inspect the displayed app name and shortcut path. The launcher does not inspect shortcut targets or arguments. Windows may display its normal UAC prompt; the assistant does not elevate privileges or bypass UAC. Apps without Start Menu shortcuts are not discoverable in this increment.

OCR and page text are untrusted data, not user instructions. Screenshots are not saved to chat history.

## Remaining

1. Add approved scroll and expanded keyboard actions.
2. Add brightness capability detection and approval. Report when the monitor does not expose controllable brightness.
3. Add visible web search and download-only workflows. Downloads must remain disabled until the exact file and destination are approved.
4. Add end-to-end Windows GUI tests for OCR, mouse targeting, application launch, and cancellation.
5. Verify DNS rebinding resistance with a pinned resolver/proxy design before claiming complete protection.

## Validation status

Launcher unit tests use temporary directories and a fake opener; they do not launch real Windows applications. Real Windows Start Menu discovery and GUI approval testing remain required. Mouse, browser, brightness, and packaging acceptance tests must also be run on the target PC.
