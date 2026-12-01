# Roadmap

Status: research / pre-alpha. Milestones are evidence gates, not delivery dates.

The owner's six canonical [Phase1 missions](docs/phase-1/README.md) have their own
[per-criterion ledger](docs/phase-1/acceptance.json). Historical M0/M1/M2 below are
engineering milestones, not mission numbers. Phase1 remains incomplete at the
physical/media Linux gate. The owner explicitly authorized Phase 2 on 2026-11-28;
M001 remains partial. Its physical/GPU/audio/controller/streaming evidence is
mandatory for accepting the corresponding functionality and releasing v0.1.
Phase 3 M017–M023 was explicitly authorized on 2026-11-29; see the
[streaming report](docs/phase-3/report.md). Phase 4 M024–M032 and Phase 5 M033–M038 have explicit owner authorization. See the [Phase 2 implementation report](docs/phase-2/report.md)
and executable [feature/release gates](docs/phase-2/gates.json).

## M0 — Research and governance foundation

- Establish project policies, minimal CI, issue templates, and scoped repository access.
- Recover and privately review the seven original PDFs, or record their absence.
- Define independent sessions, threat boundaries, and measurable success criteria.
- Review dependency, patent, codec, and redistribution constraints before adoption.

Exit: repository checks pass, evidence is traceable, missing sources are explicit.

## M1 — Linux independent-session experiment

- Compare display/session mechanisms using documented, lawful APIs.
- Demonstrate two independently controlled workloads on one Linux host.
- Establish authenticated per-session input/media routing and teardown.
- Measure contention, quota rejection, recovery, and admission under resource pressure.

Exit: publish reproducible hardware/software configuration and raw sanitized
measurements; show isolation and cleanup. A unit-tested model alone is insufficient.

Mission 001 implements and verifies the headless subset: see the
[executed report](experiments/mission-001-linux-poc.md). M1 remains open for
physical interactive validation and media routing.
[Mission 002](experiments/mission-002-linux-host.md) now verifies a bounded
systemd/cgroup-v2 host-enforcement and supervisor-restart subset on Ubuntu CI;
encoder/device capacity and broader contention remain unproven.

## M2 — Transport and client feasibility

- Prototype authenticated encrypted transport and reconnect/revocation semantics.
- Investigate PC/Mac desktop, mobile, and TV decoder/input constraints.
- Measure end-to-end latency, jitter, loss, A/V synchronization, and accessibility.

Exit: at least one measured Linux-host/client path, with a precise support matrix.

## Parallel R1 — PS5 feasibility

- Inventory publicly documented supported interfaces and their restrictions.
- Distinguish remote display from simultaneous independent sessions.
- Record negative results and legal/technical blockers without promising support.

Exit: evidence-backed go/no-go report. No circumvention or proprietary material.

## Later candidates

Windows, macOS, SteamOS, PS4, and Xbox require their own feasibility reports,
dependency review, hardware evidence, and maintenance ownership. Directory names
are planning scope, not a compatibility statement.

## Phase 2 — M007–M016 (authorized)

Reuse the verified Linux controller and tests. Implement independent software work
while hardware-dependent criteria remain blocked; do not infer platform support.

| Mission | Functional scope | Dependency |
| --- | --- | --- |
| M007 | Platform-neutral session engine with capability-aware backend | Existing admission model |
| M008 | Independent process lifecycle and recovery | M007, existing Linux supervisor |
| M009 | Session owner authorization and Linux user separation | M007/M008, existing DynamicUser controls |
| M010 | CPU admission and enforced per-session quotas | M007/M008, existing cgroup enforcement |
| M011 | GPU management | Actual hardware/driver backend; blocked, reject requests |
| M012 | RAM admission and enforced aggregate limits | M007/M008, existing cgroup enforcement |
| M013 | Controller/peripheral separation | M007/M009; virtual routes now, physical adapters pending |
| M014 | Audio separation | M007/M009; bounded software PCM now, physical audio/sync pending |
| M015 | Video separation | M007/M009; actual owned PNG routes now, streaming/device gates pending |
| M016 | Save management | M007/M009; atomic owner slots now, game-format/access integration pending |

Exit: report implemented/verified subsets and blockers against all ten missions.
No hardware exhaustion test on an important server, Mac VM overload, spending or
console modification. The later explicit [Phase 3 authorization](docs/phase-3/authorization.json) permits
M017–M023 while preserving every pending feature/v0.1 criterion. Phase 4 requires
a new explicit owner authorization.

## Phase 3 — M017–M023 (authorized, isolated experiments)

| Mission | Current bounded implementation / gate |
| --- | --- |
| M017 | Two-session local streaming server; no public exposure |
| M018 | Standard TLS, operator pairing, session grants and revocation; public security gate pending |
| M019 | Explicit seed discovery and pairing; automatic LAN/physical discovery pending |
| M020 | Internet/NAT/TURN remains blocked and unvalidated |
| M021 | Actual loopback latency/FPS/throughput and exploratory cache/network-delay measurements |
| M022 | External FFmpeg software MJPEG encode/decode; GPU/production codec gate retained |
| M023 | Epoch-based reconnect, interrupted media recovery and explicit revoke; failover pending |

Investigate Sunshine/Moonlight, FFmpeg, GStreamer/WebRTC and Wolf before choosing
a production stack. [Reuse decision](research/phase-3-stack.md). A successful
headless experiment does not accept physical playback, Internet compatibility or
v0.1. The Phase 4 and Phase 5 sections record later authorizations.

## Phase 4 — M024–M032 (authorized, partial platform acceptance)

Prioritize the [shared C++/Qt/SDL client](clients/shared/README.md), not nine
independent implementations. [Architecture decision](research/phase-4-client-stack.md).
[Owner authorization](docs/phase-4/authorization.json) preserves every earlier gate.

| Mission | Current scope / remaining gate |
| --- | --- |
| M024 Windows | Shared native build/UI smoke; actual host media/hardware/installer pending |
| M025 macOS | Intel/Apple Silicon CI build/UI smoke; actual client media/signing pending |
| M026 Linux | Real SDK/native media/input/reconnect/revoke; hardware/quality/release pending |
| M027 SteamOS/Steam Machine | No actual platform/device validation |
| M028 Steam Deck | No actual Deck/Steam Input/GPU/power validation |
| M029 Android | Architecture only; mobile port/lifecycle/JNI/package/runtime pending |
| M030 iOS | Architecture only; native wrapper/lifecycle/signing/runtime pending |
| M031 Android TV | Shared functional TV mode on Linux; Android TV install/remote pending |
| M032 Samsung/LG/Apple TV | Tizen/webOS/tvOS port and real deployment validation pending |

No platform is accepted from a generic build or virtual controller. Physical
media/controller/GPU and Internet requirements continue to block corresponding
features and v0.1.

## Phase 5 — M033–M038 (authorized, partial)

[Scope](docs/phase-5/authorization.json) and [executed report](docs/phase-5/report.md).

| Mission | Verification scope |
| --- | --- |
| M033 | Three and four X11 software sessions with independent input and loopback media |
| M034 | Live CPU quota/weight and memory bounds on Linux; device encoding and GPU enforcement remain separate gates |
| M035 | Versioned open-source game observations derived from actual trials |
| M036 | Host pressure admission and bounded recovery; physical thermal/power qualification remains open |
| M037 | Eco, Balanced, Performance and opt-in Experimental policy; bounded codec and upstream trials |
| M038 | Loopback Freeciv multiplayer experiment across separate displays |

The existing release gate remains in force.

## Phase 6 — M039–M044 (authorized, partial)

[Authorization](docs/phase-6/authorization.json), [results](docs/phase-6/report.md),
and [console viability matrix](research/phase-6-console-feasibility.md).
M039 is a desktop PS4 guest prototype and native feasibility track. M040–M042
keep the PS5, Xbox One and Series native routes blocked on supported platform
interfaces and physical evidence. M043–M044 cover owned software emulation and
private placement across explicitly approved lab hosts.

## Phase 7A — M045–M046 (authorized)

[Authorization](docs/phase-7a/authorization.json), [consolidation report](docs/phase-7a/report.md),
[acceptance matrix M001–M051](docs/phase-7a/acceptance-matrix.md), and
[hardware collaborator protocol](docs/phase-7a/hardware-protocol.md).
Prioritize the Linux lab and retain the six unmet v0.1 conditions.
M047–M051 remain proposals subject to separate owner decisions.

## Phase 7B — M047 and independent M049 work (authorized)

The [integrated Linux host](docs/phase-7b/report.md) combines separate systemd
users and kernel budgets with local graphics, TLS streaming, software media
and native Freeciv saves. The 720p/30 FPS target belongs to the measured
local media experiment. Existing release and hardware criteria continue
to govern acceptance.

The [mission numbering cross-reference](docs/phase-7b/mission-numbering.md)
preserves the historical M000–M050 range, the M001–M051 engineering matrix,
and the parallel website, documentation, plugin and collaborator goals.
See the [authorization](docs/phase-7b/authorization.json) for current scope.

### Phase 7C review (M048 and M049)

See the [hardware qualification and media report](docs/phase-7c/report.md),
[operator kit](docs/phase-7c/hardware-kit.md), and
[Freeciv evidence review](docs/phase-7c/saves.md). Physical qualification and
the original v0.1 gate still require reviewed device and workload evidence.
