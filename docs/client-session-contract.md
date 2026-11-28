# Proposed client identity, authorization and session contract

Phase 1 M006 design input. Review date: 2026-11-28. Status: **proposed, not
implemented or security-validated**. Related design issues: #2 and #9. This is a
phase-1 specification, not authorization to begin phase 2 or expose a service.
The local [app prototype](../design/prototype/README.md) illustrates user states;
it neither authenticates a device nor transmits input/media to a host.

Every number in this document is a **proposed design bound**, chosen to make later
implementation reviewable. None is an observed benchmark, approved production
configuration or tested security property. The host experiments provide only the
narrow local properties recorded in their own reports.

## Parties and trust boundaries

The host owner explicitly approves a paired client identity. A paired client
proves possession of its own key, then separately requests permission for a
specific session and input/media routes. Pairing alone does not authorize a
workload, physical input device, capture source, encoder or privileged host action.
The host supervisor is authoritative for admission, route ownership and revocation;
clients cannot create a valid allocation or select arbitrary host process/display IDs.

Clients, discovery advertisements, network packets, media bitstreams and metadata
are untrusted. Verify the peer and authorize the requested operation before
allocating a workload, decoder, capture device or encoder. Pre-authentication
handshakes themselves have bounded time/memory and rate limits. The future decoder
must validate dimensions/lengths and run within the reviewed client isolation model;
authenticated media can still be malformed.

The root controller used by the Ubuntu experiment is a trusted local test tool.
Its private file mailbox, X cookies and dynamic-user services are **not** this
remote authentication protocol. Exposing that mailbox or accepting arbitrary
remote commands into that controller is outside the proposed architecture.

## Identity and route binding

| Field | Proposed meaning and validation |
| --- | --- |
| `host_instance_id` | Fresh unpredictable 128-bit value for each supervisor boot; not a machine serial number. Old-instance grants fail after restart. |
| `client_id` | Host-assigned opaque identifier bound to an approved client public key and explicit permissions; the display name is not an identity. |
| `session_id` | Fresh unpredictable 128-bit allocation identifier, scoped to the current host instance; knowledge of the label grants no permission. |
| `authorization_epoch` | Host-controlled monotonic generation for this session/grant. Revocation, input-owner changes and successful reconnect rotate it. Never let the client choose it. |
| `route_id` | Host-created opaque route handle scoped to this session, client, epoch and direction; separate media and input handles. It is not an X display number or file path. |
| `sequence` | Unsigned 64-bit application sequence within one client/route/epoch. Reliable control/input commands strictly increase; reuse, rollback or exhaustion closes that route. |
| `grant` | Short-lived host-issued authorization bound to the authenticated client key, host instance, session, epoch, route directions, expiry and allowed operations; not a reusable bearer URL. Exact encoding/signature library remains undecided. |

The authenticated channel and each accepted command bind the complete tuple:
`host_instance_id + client_id + session_id + authorization_epoch + route_id +
direction + message_type + sequence`. Integrity protection covers the metadata
and payload. A client-supplied session label is compared to its authenticated
principal and current host-side grant; it never acts as the lookup permission.

Validate the schema, lengths, grant, epoch, lease ownership and sequence before
routing input or delivering media. Recheck current authorization immediately before
host input injection so a queued command cannot pass after revocation. Atomically
change route ownership with the lifecycle transition. Permit one input-controlling
client per session in the initial design; view-only sharing requires a separate,
explicit grant and is not silently enabled by pairing.

Transport encryption does not replace these application checks. For media,
sequence/replay rules must respect the selected transport's documented reordering
model; propose a bounded 128-frame replay window rather than requiring every media
packet to arrive in order. New epochs cannot accept frames from an old replay window.
The receiving client checks session/route/epoch before handing a frame to a decoder.

## Pairing and first trust

Proposed user flow:

1. The owner starts pairing locally on the host. Create one challenge with a
   120-second lifetime. A QR invitation carries at least 128 random bits plus the
   host public-key fingerprint. A manual fallback displays a fresh random eight-digit
   code. Neither is a permanent password or proof of host authenticity by itself.
2. The client verifies the host identity through a trusted certificate or an
   out-of-band fingerprint comparison against the owner's host screen. There is
   no silent acceptance of a changed host key. Discovery names/IP addresses alone
   do not authenticate the host.
3. Over the verified encrypted channel, the client presents the challenge and
   proves possession of its proposed device key. The host screen shows the new
   client identity and requested scope for explicit owner approval. A short manual
   code requires this local approval and the same host-identity check.
4. Consume the challenge atomically at successful approval; expire it on timeout,
   cancellation, five failed attempts, replacement challenge or host restart. A
   consumed challenge cannot pair a second key or resume a session.
5. Store only the approved public identity/permissions on the host and private
   device key in the appropriate client credential store. Session authorization
   remains a separate step. Show an owner-visible paired-device revocation list.

Proposed rate bounds: five attempts per challenge, ten pairing attempts per
network source per minute, thirty across the host per minute, and a sixty-second
cooldown after a limit. A source address is a throttling hint, not an identity;
shared networks need a bounded recovery path. Use generic denial responses that
do not reveal pairing-code validity or enumerate client records. Secure randomness,
key algorithms, challenge binding and abuse behavior need library/security review
before any implementation; these UI choices are not a custom cryptographic protocol.

## Lifecycle and user-visible behavior

| State | Allowed behavior | Transition and required cleanup |
| --- | --- | --- |
| `requested` | Parse a bounded request and authenticate its client; no expensive workload/media allocation | Valid client plus explicit session authorization -> `authorized`; denial/timeout -> `terminated` |
| `authorized` | Show approved session scope and confirm owner/client intent; no input/media route is live | Atomic resource/device admission -> `reserved`; expiry/revoke -> `draining` |
| `reserved` | Own an explicit CPU/memory/device/encoder budget and provisional routes | Successful workload/media initialization -> `running`; any partial failure -> `draining` with complete rollback |
| `running` | Accept only current client/route/epoch commands and deliver authorized media | Transport loss -> `disconnected`; owner end/revoke/error -> `draining` |
| `disconnected` | Disable input, release all pressed controls, stop media delivery; retain the bounded workload reservation for at most 30 seconds | Fresh authenticated reconnect plus still-valid host authorization -> `running` under a new epoch; timeout/revoke -> `draining` |
| `draining` | Reject new input/reconnect; revoke grants and close media before teardown | Stop/reap workload and release actual OS/device ownership, then bookkeeping -> `terminated`; failed cleanup remains an operator-visible error, not falsely free capacity |
| `terminated` | No routes or grant may be used | Terminal session state. “Start again” creates a new request/session ID and fresh authorization, never resurrects this one. |

A proposal expires after five minutes if an `authorized` request has not been
reserved. Proposed session grants have a five-minute maximum lifetime and refresh
only while the same live authorization remains valid. The UI must distinguish
“connection lost, attempting to reconnect” from “access revoked” and “host restarted.”
A local client back button or app suspend is not authority to keep streaming in
the background or transfer input to another session.

**Disconnect is recoverable only within the live lease; revoke is terminal.** On
revocation, rotate/invalidate the authorization epoch, prevent subsequent queued
injection, close all media/input routes, release pressed input and enter draining.
A successful cryptographic reconnect cannot override the current revocation state.
Revoke paired-device permission separately from stopping one session; removing a
paired device terminates all grants associated with that device key.

Host restart creates a new host instance and invalidates outstanding challenges,
session grants, reconnect leases and route handles. Reconcile/terminate old local
workloads before fresh admission. Persisted approved public device keys may identify
a known device, but it must authenticate again and obtain fresh session authorization.
Persist device revocation so a restart does not re-enable a removed key. The Linux
experiment verifies local stale-unit cleanup only, not these remote grant properties.

## Proposed queue, rate and retention limits

| Surface | Initial bound | Required behavior at the bound |
| --- | --- | --- |
| Unauthenticated request | 16 KiB decoded envelope, 5-second handshake deadline, at most 8 concurrent handshakes | Reject before unbounded parsing, decompression or allocation; apply host/source rate limits |
| Control messages | 16 KiB each, 16 queued per client, maximum 5-second queue age | Bound memory; reject excess and show a recoverable error without carrying stale commands into another epoch |
| Input | 250 events/second per controlling client, burst 32; queue 64, maximum 50 ms event age | Coalesce stale analog/motion state; preserve ordered key/button transitions. If transition safety cannot be maintained, release all controls and disconnect the input route rather than leave a held key. |
| Video | At most 3 queued encoded frames and 12 MiB total; 4 MiB per frame; maximum 200 ms queued age | Discard stale frames; renegotiate or fail if one permitted frame cannot fit. Codec/dimension limits still require review. |
| Audio | At most 200 ms and 256 KiB queued | Drop/reset according to the later A/V policy; do not grow an unbounded backlog |
| Concurrent ownership | Initial experiment target: 2 sessions per host namespace, 1 controlling client per session | Authenticate, then reject admission atomically when any discovered/approved resource is unavailable; an unvalidated encoder has zero available slots |
| Disconnected reservation | At most 30 seconds | Stop/reap and release after expiry; never resume a revoked or old-host-instance session |
| Pairing challenges and session secrets | Memory only; delete on consumption, expiry, revoke, restart or termination as appropriate | Never log, include in URLs or store in ordinary app preferences |
| Local security-event metadata | Proposed maximum 24 hours, size cap 10 MiB, rotation; content recording off by default | Exclude secrets, input contents, media, full network addresses and persistent hardware IDs; make export an explicit reviewed action |

These are review targets, not latency promises. Later implementation must test
worst-case message sizes, decoded dimensions, compressed-message expansion,
queue overflow, decoder allocation and release semantics. The static prototype
cannot enforce or demonstrate these limits. Telemetry/upload is not implied by
local logging; microphone, camera, clipboard and file transfer require separate
permission/scoping decisions and remain off in the initial design.

## Credential storage boundaries

Private device/host keys and refresh-equivalent secrets belong in a reviewed
OS credential mechanism, isolated from ordinary preferences and debug logs.
Potential native routes include Apple's Keychain, Android Keystore and Windows
credential facilities; their APIs have different key/access-control guarantees
and are not interchangeable promises of hardware-backed storage. Platform/version
and account-session behavior must be tested before enabling remembered pairing.
[Apple Keychain](https://developer.apple.com/documentation/security/keychain-services),
[Android Keystore](https://developer.android.com/privacy-and-security/keystore),
[Windows credential management](https://learn.microsoft.com/en-us/windows/win32/secauthn/credentials-management).

If a selected TV/browser environment cannot meet the storage and key-possession
requirements, use an explicitly scoped per-launch authorization flow and disable
“remember this device”; do not fall back to plaintext preferences, localStorage,
clipboard or a shareable URL. Browser-origin/XSS risks require a separate design
review. Do not request PlayStation or other third-party account passwords as a
substitute for host pairing. Recovery from a changed/lost host key requires owner
confirmation and fresh pairing, not silently trusting the old display name.

## Transport alternatives — no stack selected

| Candidate | Documented transport property | Proposed role and unresolved work |
| --- | --- | --- |
| WebRTC: DTLS-SRTP media and DTLS-protected data channels | The WebRTC security architecture secures media using SRTP with DTLS key establishment and secures data channels using DTLS | Candidate for an interactive audio/video path. Authenticated signaling must bind peer identities/fingerprints to this session contract; ICE/TURN privacy, relay operation/cost, codecs, dependency licenses and native/TV availability remain unapproved. [RFC 8827](https://www.rfc-editor.org/rfc/rfc8827.html) |
| QUIC with TLS | QUIC integrates the TLS handshake for key establishment/authentication and protects packets; streams provide multiplexed communication. Unreliable datagrams are an additional extension, not a property to assume for every library | Candidate for native media/control. Requires framing, authorization, congestion/media policy, datagram support and a reviewed implementation. Disable 0-RTT for pairing, grants, input, revocation and other state changes because early data has replay concerns. [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html), [RFC 9001](https://www.rfc-editor.org/rfc/rfc9001.html), [RFC 9221](https://www.rfc-editor.org/rfc/rfc9221.html) |
| WSS: WebSocket over TLS | WebSocket frames run over TCP; `wss` uses TLS. Browser Origin handling is separate from client identity/authorization | Candidate for a bounded control/signaling path. TCP delivery/retransmission may delay later messages; suitability for interactive media must be measured. Enforce expected origins for browser callers, authenticate the device and recheck each grant; cookies or a successful WebSocket upgrade alone are insufficient. [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455.html) |

The roles and tradeoffs in the right column are project design inferences, not
measurements or protocol guarantees about AnyDualPlay. Transport-level peer
security does not decide which client may control which workload. No SDK,
cryptographic algorithm suite, codec, relay, hosting service or production runtime
dependency is approved by this comparison. Do not copy old mandatory cipher examples
from a historical RFC into a future configuration without checking current standards,
errata, platform support and the selected implementation's security guidance.

## Verification gate before implementation or exposure

Phase-1 acceptance is a coherent documented contract reflected in client states
and explicitly labeled design-only. Runtime verification belongs to a separately
approved next phase and must include:

- Unauthenticated allocation attempts, spoofed client/session IDs, wrong direction,
  stale host instance/epoch, duplicate sequences, oversized messages and queue floods.
- Pairing expiry, consumption races, incorrect-key proof, rate-limit behavior,
  changed host-key refusal and revocation of every grant for a removed device.
- Disconnect/reconnect with held input, revoke racing queued input, old media after
  epoch change, simultaneous control claims and rejection of a second input owner.
- Host restart, persisted device revocation, stale local workload reconciliation,
  partial resource allocation failure and capacity release only after OS teardown.
- Trusted-channel establishment, storage extraction/access boundaries, privacy
  review of exports, client decoder isolation and malformed authorized media.

Each case needs executed evidence against the eventual implementation; UI state
changes and these requirements are not substitutes. Physical hardware, network,
codec and platform feasibility retain their own gates. No phase-2 work begins
until the owner approves it.

## Primary sources

Accessed 2026-11-28: RFC 8827 (WebRTC security), RFC 9000/9001 (QUIC and TLS),
RFC 9221 (QUIC datagrams), RFC 6455 (WebSocket), and the official platform storage
documentation linked above. These sources support protocol/API descriptions only;
all AnyDualPlay identities, states, bounds and choices remain proposed project design.
