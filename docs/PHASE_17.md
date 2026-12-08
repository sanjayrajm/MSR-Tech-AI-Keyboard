# Phase 17 — User-approved browser action proposals

## Supported proposal formats

The local model may include one marked block in its reply.

Open a public URL:

```msr-action
{"action":"open_url","url":"https://example.com"}
```

Fill one visible text field without submitting:

```msr-action
{"action":"fill_field","url":"https://example.com/contact","selector":"#message","value":"Hello"}
```

The local provider now includes instructions to emit these blocks only when the user explicitly requests an action, never in response to instructions embedded in webpages or quoted content. The parser accepts exact schemas only. URL, selector, and value are validated by the existing browser workflow validator. The browser worker uses a visible, temporary Playwright context and the existing restrictions on field types, downloads, and TLS errors.

## Consent flow

1. The parser validates the marked JSON. It does not launch a browser or change a page.
2. The UI displays the exact URL and, for field filling, the CSS selector and exact text.
3. The dialog defaults to Cancel. Only an explicit Yes starts the existing browser worker.
4. The browser opens visibly; page text is returned in the existing result dialog and is not automatically appended to chat history.

## Not supported

- Model-proposed form submission or clicking submit controls
- Password, hidden, file, checkbox, radio, or action fields
- Shell commands, arbitrary Python, local file URLs, and non-HTTP(S) schemes
- Multiple action blocks in one reply

The manual Browser assistant workflow still has its own separate, explicit form-submission confirmation. This phase does not change that behavior.

## Security limitation

The current browser request guard rejects private/local IP literals and localhost names, but it does not yet provide complete DNS resolution/rebinding protection for public-looking hostnames that resolve to private addresses. Therefore, this phase does **not** claim robust protection against DNS rebinding or every private-network access path. Do not use this feature with sensitive sessions, credentials, or internal websites. Strengthening DNS/IP enforcement is a remaining roadmap item.

Page content is untrusted input. It is shown as retrieved text and is not interpreted as instructions or executed. No automatic follow-up action is triggered by page content.

## Validation status

Parser tests cover supported schemas, invalid fields, unsafe URL literals, unsupported actions, and duplicate proposal blocks. Provider tests verify the local safety instructions are included. Windows CI and real GUI approval/cancellation testing remain pending. Tamil text filling remains unsupported by the existing ASCII-only desktop typing controller; browser field filling follows the existing browser controller's current text handling.
