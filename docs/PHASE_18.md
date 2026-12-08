# Phase 18 — Desktop perception, safe interaction, and network guardrails

## Scope

Phase 18 expands the assistant from approved text entry and public-site reading toward a user-supervised desktop agent. The target experience includes screen reading, OCR-based target discovery, mouse movement/clicking, keyboard shortcuts, opening installed applications, brightness adjustment, Google/web search, and controlled downloads.

## Implemented in this phase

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

The DNS guard and unit tests are committed. The desktop perception and interaction items above are planned, not yet implemented. Windows GUI, physical monitor brightness, and browser integration tests must be run on the target PC before release.
