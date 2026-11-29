# AnyDualPlay architecture and evidence boundaries

Status: research / pre-alpha. Updated 2026-11-29. **Production remote play remains
proposed; local Linux enforcement and a two-client encrypted loopback media path
are implemented and measured.** Internet, physical playback and production support
remain unestablished. See the [Phase 3 report](phase-3/report.md).

## Implemented host experiments

| Component | Actual scope | Evidence and limitations |
| --- | --- | --- |
| Resource admission reference model | Thread-safe local CPU/memory/encoder reservation bookkeeping | `core/session_budget.py` and unit tests. It is not OS enforcement, authentication or a sandbox. |
| Owned X11 workloads and local supervisor | Two Xvfb instances, test-generated input, distinct framebuffer output, process-group lifecycle and per-process limits | [Linux PoC report](../experiments/mission-001-linux-poc.md) and [raw evidence](../experiments/evidence/mission-001/result.json). Real headless rendering/input, no physical display/controller, GPU/audio or remote transport. |
| Disposable-host systemd controller | Distinct dynamic users, aggregate cgroup CPU/memory/task limits, local private mailbox, complete unit teardown and same-token restart reconciliation | [Host-enforcement report](../experiments/mission-002-linux-host.md) and [raw evidence](../experiments/evidence/mission-002/result.json). One Ubuntu 24.04/systemd-255 scope; root and owned test applications are trusted. This is not a network endpoint or a verified hostile-code boundary. |

Both historical Linux experiment reports support canonical phase-1 **M001**. The
second report's historical “Mission 002” name is not canonical M002 PS5 research.
[The documentation index](phase-1/documentation-index.md) preserves that mapping.
The measured systemd OOM test explicitly adjusts only its own soft-memory threshold
while keeping its hard maximum; broader resource/device and hardware evidence is
still incomplete. Do not extrapolate this experiment to the important private
Debian server, other distributions, SteamOS or consoles.

The [Phase 2 engine](phase-2/report.md) connects the existing host backend to local
owner capabilities, routes and atomic saves. The [Phase 3 experiment](phase-3/report.md)
adds actual TLS pairing, MJPEG/PCM, remote input and reconnect/revoke on loopback.
Its same-UID media backend does not inherit DynamicUser/cgroup isolation merely
because the separate host backend has verified those properties.

## Proposed production remote system

A future production host supervisor would authenticate a client, authorize a specific
session, reserve approved resources, start one independent workload, create
bound capture/audio/input routes, encode media and deliver it over an encrypted
transport. A desktop, mobile or TV client would verify the host, obtain session
permission, decode only its authorized media and submit input for its current
input lease. The [client session contract](client-session-contract.md) defines the
proposed identities, states, pairing/reconnect behavior, bounded queues and storage.
The [remote-app prototype](../design/prototype/README.md) illustrates states locally;
its screen transitions are design validation, not a working transport or client.

The local experimental mailbox must remain local and trusted. It cannot be exposed
to remote callers as an implementation shortcut. A remote control gateway needs
a separately reviewed unprivileged parsing/authentication boundary and a narrow,
authorized interface to any privileged resource supervisor.

## Independence contract

Every session needs separate workload state, client authorization, input ownership,
media route, resource budget and lifecycle. A client must never choose a peer's
host process, display, file path or device by supplying an opaque session label.
Bind the authenticated client, host instance, session, authorization epoch, route,
direction and sequence to each accepted operation. One initial controlling client
owns a session's input lease; sharing requires another explicit permission model.

Terminating, disconnecting or revoking one session must not route input into a
peer or leak its media. A mirrored console output fails the separate-workload
contract regardless of how many screens receive it. Shared GPU/encoder and
physical-input ownership need discovered capacity and explicit admission; those
routes are not implemented by the existing reference model or headless experiments.
The [PS5 report](../research/ps5-feasibility.md) gives a public-interface-scoped
NO-GO for the target, with no hardware execution or undocumented-capability claim.

## Trust boundaries and lifecycle

Clients, networks, discovery metadata and codecs are untrusted. Authenticate and
authorize before expensive allocation. The proposed lifecycle is:

`requested -> authorized -> reserved -> running -> disconnected -> running`

Any denial, error, expiry, user stop or revocation can instead lead through
`draining -> terminated`; only a still-authorized disconnected lease can return
to running, under a new epoch. A terminated or revoked session cannot be resumed.
Host restart forces fresh authentication/session authorization and invalidates
old route/grant instances. Persisted pairing does not preserve runtime permission.
See the [contract transition table](client-session-contract.md) for edge cases.

Resource teardown must disable routing first, stop/reap actual OS workloads and
release devices/encoders, then release bookkeeping. Failed teardown cannot be
reported as free capacity. The headless host experiment verifies its own local
cleanup/restart subset. The loopback lab now verifies ephemeral grants, sequenced
input, reconnect epochs and revocation; durable identity, hostile-code/decoder
isolation and public-service security are still pending production requirements.

## Phase-1 deliverables and deferred implementation

Phase 1 can establish source-backed research, reviewed UI/brand/community designs,
reconstructed documentation and bounded host evidence. It does not turn a mockup
or a protocol requirement into production behavior. The owner has authorized
Phases 2 and 3 while retaining partial prior work and mandatory feature/v0.1
gates. Phase 4 has explicit owner authorization; Phase 5 requires a new decision.

Transport candidates (WebRTC, QUIC/TLS and WSS), codecs, client toolkits, pairing
cryptography, persistent identity storage, telemetry consent, accelerator/device
access and public-service operations remain decisions requiring evidence and
[dependency/license review](dependencies.md). The client contract compares primary
standards without approving a production stack. Broader measured network latency,
A/V sync, mobile/TV platform support and physical two-user operation remain open.

## Shared native client increment

The [C++/Qt/SDL client](../clients/shared/README.md) reuses one SDK across the
desktop and TV shell. Qt handles standard TLS/networking, metadata-bounded image
decode and widgets; SDL supplies audio/controller APIs. The live Linux replay
uses actual session images, private audio playback/monitor captures and authorized
input/reconnect/revoke. Builds/UI smoke on other desktops are narrower evidence
than actual client hardware or Linux-host media tests. Earlier feature/release
gates and same-UID lab isolation limitations remain; no public transport is added.
