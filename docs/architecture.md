# AnyDualPlay architecture and evidence boundaries

Status: research / pre-alpha. Updated 2026-11-28. **The remote-play architecture is
proposed; narrow local Linux host experiments are implemented and measured.** No
end-to-end remote client, encrypted media path or production support is established.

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

## Proposed remote system

A future host supervisor would authenticate a client, authorize a specific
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
cleanup/restart subset; remote revocation, replay resistance, encrypted route
binding, credential storage and decoder isolation are still proposed requirements.

## Phase-1 deliverables and deferred implementation

Phase 1 can establish source-backed research, reviewed UI/brand/community designs,
reconstructed documentation and bounded host evidence. It does not turn a mockup
or a protocol requirement into production behavior. Phase 2 requires owner approval.

Transport candidates (WebRTC, QUIC/TLS and WSS), codecs, client toolkits, pairing
cryptography, persistent identity storage, telemetry consent, accelerator/device
access and public-service operations remain decisions requiring evidence and
[dependency/license review](dependencies.md). The client contract compares primary
standards without approving a production stack. Broader measured network latency,
A/V sync, mobile/TV platform support and physical two-user operation remain open.
