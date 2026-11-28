# Phase 1 M006 — Remote application design

Status: **design package and local scenario prototype; no remote client implemented**.
Date: 2026-11-28. Covers desktop, mobile/tablet and TV interaction design. It does
not establish platform, decoder, controller, network or store compatibility.
Related issues: #2, #9, #10, #11. Research / pre-alpha.

## Scope and product structure

The [inspectable local prototype](../../design/prototype/index.html) has three
layout modes and the same core information architecture: example host, two named
sessions, permission state, current input owner, a session view, connect/disconnect
controls and an explicit exit. A permanent outer label states that this is a local
design preview with no connection, credential or media stream.

Desktop uses a persistent host/session rail beside the session surface. Mobile
uses a compact brand header, two session buttons, a stacked surface and full-size
actions. TV increases viewing scale and focus strength; arrow keys move spatially
between visible controls, Enter activates native buttons and Escape returns to
session selection or dismisses the confirmation dialog. This is a browser-keyboard
proxy for D-pad design, not a tested physical TV remote.

## Screens and scenario states

| State / screen | Required visible information | Action and safe next state |
| --- | --- | --- |
| Host/session selection | Named host and alpha/beta session; separate status for each | Selection never sends input or inherits another session's grant |
| Unpaired | Input off and approval requirement | Request pairing; show bounded request state |
| Waiting for host | Session identity and example comparison code; explicit no input | Host approves/denies; expiry cancels; client can cancel |
| Approved | Device/session approval is visible | Connect only to the selected approved session |
| Connected | Session identity, input owner and explicit disconnect/end-access actions | Example input increments only that session's counter |
| Disconnected / network lost | Input off, state retained locally, reconnection needs approval | Reconnect returns to host approval, not directly to running |
| Pairing denied / expired | No permission was granted; actionable explanation | New request rather than reuse of an old code |
| Access ended locally/by host | Input off; new host approval required | Fresh pairing request, never silent reconnect |
| End-access confirmation | Exact selected session; other session remains distinct | Cancel preserves state; confirm removes this device's access |
| Preferences | Essential status remains visible; unavailable capabilities explained | No simulated codec/GPU/quality support claims |

In the prototype, “Host approves/denies”, network loss and host revocation appear
only in an explicitly separate **Preview controls** area, not as real client powers.
Pairing text is fixed dummy data labeled as an example, never an actual secret.
No network call, telemetry, storage, real input injection or media decoding exists.
Only the selected in-memory session changes; reloading resets all preview state.

## Authorization, routing and privacy requirements

The proposed [client session contract](../client-session-contract.md) owns real
protocol decisions. The mock does not implement or validate cryptographic identity,
trust establishment, authorization epochs, replay resistance, queues or transport.
A production flow must authenticate and authorize before costly allocation; bind
input/media to the exact session/grant; stop input when connection or authorization
is uncertain; and require current authorization to reconnect. A revoked grant must
never be revived by a cached UI state. No credential is placed in a URL, log,
screenshot, analytics payload or unprotected persistent client storage.

Pairing design calls for a short-lived comparison code displayed at both endpoints,
explicit approval on the host and a named device/session confirmation. The duration
shown is a design proposal (two minutes), not a measured or implemented protocol.
Rate limits, actual key material and transport selection remain security design
work. The source prototype has no external libraries/assets or remote endpoints.

## Accessibility and responsive requirements

- Native buttons, labeled inputs and headings; explicit session selection through
  aria-pressed, meaningful status text and a polite live status region.
- Minimum 48 px controls; visible 3 px keyboard focus (4 px in TV mode); no meaning
  relies on color alone. Mobile layout stacks controls instead of shrinking them.
- Modal end-access confirmation with a visible cancellation action; focus moves to
  a sensible surviving action after confirming. Escape does not revoke access.
- Essential access/input status stays visible even when exploring caption preferences.
- Reduced-motion setting disables layout transitions. No looping animation/video.
- A screen-reader and physical touch/D-pad audit remains required before application
  implementation can claim accessibility conformance.

## Acceptance and evidence

| Design-stage criterion | Evidence and limit | State |
| --- | --- | --- |
| Desktop/mobile/TV screen specifications | This document, local mode controls and CSS breakpoints | Authored |
| Pair/approve/connect/disconnect/reapprove/revoke/error flows | Local JS state transitions, scenario controls and confirmation dialog | Interactive preview |
| Two session identities remain distinct | Independent state/counter objects; Alpha retained its counter while Beta remained unpaired in actual Chrome | Browser-observed core flow |
| Input stops on disconnect or revocation | Actual Chrome disconnect/reconnect and keyboard-confirmed end-access flow | Browser-observed design flow |
| Privacy and unsupported capabilities explicit | No network/persistence APIs, CSP connect-src none, example credential label | Source verified |
| Accessibility basics and responsive structure | Native controls/live region/reduced-motion source; visible focus and desktop/mobile-container/TV layouts reviewed in Chrome | Bounded review; no accessibility certification |
| Real client transport/media/controller integration | No implementation, protocol conformance or hardware tests | Out of Phase 1 design scope |

[Validation details and observed limits](../../design/VALIDATION.md) distinguish
source checks, any browser observations and untested hardware behavior. This design
package can inform Phase 2 only after the user's explicit approval of that phase.

## User-facing export

A self-contained HTML export with owned inline CSS/JS/SVG and exact CSP hashes
was delivered with the chat, alongside the approved icon and brand ZIP. It contains
no network or persistence API. [Export validation](../../design/prototype/export-checks.json)
records the hash and actual Chrome pair/approve/connect/input/revoke observations
of identical bytes on loopback. Direct file opening was denied by the current
Chrome/Documents access configuration; no browser or OS protection was changed.
This packaging adds no remote client, media or protocol implementation.
