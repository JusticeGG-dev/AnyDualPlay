# Phase 7A consolidation and release readiness

**Decision for v0.1: blocked.** The project remains research / pre-alpha.
The [owner authorization](authorization.json) covers M045 and M046. The
[51-mission acceptance matrix](acceptance-matrix.md) reconciles the six
historical ledgers, the linked GitHub issues, project reports, code paths and
available evidence. M047–M051 remain proposals.

## Phase 6 integration

[PR #61](https://github.com/JusticeGG-dev/AnyDualPlay/pull/61) was integrated into
`main` as `795d1a9771f9c0d232674da610b4d976d0bf04e1`. The exact submitted
head `216e5834442f1e7c00643cb444194b87a42f1a3c` passed all ten applicable jobs
in [run 46307992135](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46307992135).
Four explicitly dispatched experiments were skipped. The Windows CTest log was
checked for its actual SDK result. Linux ran three full desktop/TV repeats.
Each of the six clients observed 30 video frames and 10 audio chunks with
zero dropped audio bytes in the private sink and cleaned its reservations.
Build and offscreen smoke on Windows and both macOS architectures cover the
shared client, with physical media validation still open.

The original [failed attempt](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46281623989/attempts/1)
recorded a successful desktop subset followed by a generic Qt failure during
the TV run. The SDK now reads remaining buffered data at reply completion,
and the test waits for the input acknowledgment and stream completion before
advancing. It validates screenshot creation, actual input acknowledgment,
disconnection, cancellation, revocation and cleanup. Evidence includes
sanitized HTTP/network status when applicable. The first correction initially
failed to compile and was corrected before the passing revision. The original
TV failure's exact cause was unobservable from the old diagnostic.

Phase 6 review also checked Linux emulator liveness, clean exit, distinct
owned software images and tones, virtual key routing, grant handoff,
dependency digests, and the scope of the PS4 CPU-only callback. The result
for native PS5, PS4 and Xbox remains the scoped no-go on the reviewed public
interfaces. Emulation results describe desktop guests. Hybrid results
describe placement across two lab processes on a single runner.

## Linux lab consolidation

- The [install procedure](linux-lab.md) provides a relocatable user-prefix
  install with the lab host, native client and SDK, using distro dependencies.
  CI uses the installed host entry point, two separately approved slots,
  input, targeted revocation, SIGTERM cleanup and prefix removal.
- The allowlisted 640×400 software profile captures the larger Xvfb viewport
  and retains the 320×200 default. Both decoders enforce allowlisted
  dimensions and payload limits. The Python path fixes MJPEG and the pipe
  protocol explicitly and sets a codec pixel ceiling. The Qt client queues
  rapid input in session order and releases detached SDL controller handles.
  CI sends two consecutive key events in each connection epoch.
- Frame pacing subtracts processing time from its deadlines. The
  `streaming.linux_soak` replay compares the reference and revised scheduling
  at the same resolution and observes two continuous TLS sessions at 640×400.
  It verifies distinct pixels, different PCM, expected frames/chunks for
  every segment, interrupted media recovery, epoch rotation, revocation
  and peer continuity. CI retains the exact revision and software versions.
- Grant operations now serialize per session. A regression holds one
  session's operation open, observes the peer input, and verifies that
  revocation waits for the target operation. The common engine still
  serializes some local capture and lifecycle operations.
- Evidence commands with Python assertions reject optimized execution.
  Qt checks observable results and fails on cleanup problems. PowerShell
  propagates SDK test failures before the Windows smoke. Historical
  checksums were verified. Any skipped job, mock, offscreen smoke, dummy
  sink or software fixture provides only the scope described by its test.

The [retained measurements](../../experiments/evidence/phase-7a/README.md)
are from two concurrent sessions on one disposable Ubuntu runner. The first
two rows compare the same resolution and backend with different pacing.
FPS and first-frame columns show the range of the two session medians.
Input latency contains two samples per case. These are software-path
measurements on a specific runner.

| Software profile | FPS | Request to first decoded frame | Input to changed decoded pixels |
| --- | ---: | ---: | ---: |
| 320×200 fixed delay | 23.72–23.73 | 78.97–79.08 ms | 78.24–78.43 ms |
| 320×200 deadline pacing | 28.75–28.78 | 76.70–77.41 ms | 78.96–79.69 ms |
| 640×400 deadline pacing | 24.77–24.89 | 80.85–82.34 ms | 85.43–89.39 ms |

Each 640×400 session completed 100 segments in 120.33–120.55 seconds, with
3,000 decoded frames and 1,000 PCM chunks per session. Deadline pacing
improved observed 320×200 throughput by about 21% in that comparison. The
small first-frame difference requires more controlled repetitions. The
separate early-video experiment produced lower throughput and showed no
latency benefit under its within-run comparison, so the candidate keeps the
earlier packet ordering. The measurements establish no repeatable latency
improvement through the input-to-decode path.

All four recent Qt desktop/TV pairs passed, including the installed client at
640×400. Each first-round observation has 30 frames, 10 chunks and zero
discarded audio bytes. Both connected epochs exercised ordered input. The
[PR checks](https://github.com/JusticeGG-dev/AnyDualPlay/pull/62/checks)
contain current verification. Two physical client devices, game workloads
under enforced limits and an uninterrupted multi-hour run remain open.

## Global audit and blocker register

| Area | Verified scope and risk | Outstanding evidence or work |
| --- | --- | --- |
| Project records and governance | The historical Phase 1 report names “Mission 001” and “Mission 002” both supply canonical M001 Linux evidence. Canonical M002 is PS5 research. Phase 1 M003–M006 have narrower deliverable acceptance and several open administrative or recovery issues. Phase 6 uses per-mission ledgers and PR evidence. | Recover and privately review the seven original PDFs under [issue #1](https://github.com/JusticeGG-dev/AnyDualPlay/issues/1). Treat Phase 1 community evidence as historical. Keep implementation acceptance in the individual issues. |
| Process, user and resources | The loopback host has separate X11/PCM routes under one UID and owns its processes. The systemd work demonstrates DynamicUser and kernel CPU, memory and task controls in a separate backend. | Integrate enforced controls into the graphical workload path. Validate cleanup after forced process death, separate-user/audio boundaries, physical GPU allocation and sustained thermal behavior. |
| Authentication and transport | TLS 1.3, out-of-band certificate trust, local single-use codes, expiring session-bound grants, fresh epochs and targeted revocation. Scope is numeric IPv4 loopback. Session fairness improved by narrowing grant locks. | Validate the private two-device route and longer-lived recovery. Review device identity, trusted onboarding, connection fairness and total time/traffic limits before any wider exposure. |
| Software media | Fixed JPEG/PCM bounds and constrained codec invocation. The owned capture path still pays for X11 subprocess capture, PNG conversion, hashing and an external encoder on cache misses. Separate FFmpeg experiments already demonstrate persistent software H.264/AAC. | Select a maintained and fully inventoried dependency set with resolved advisories. Measure continuous motion, hardware paths, physical audio and video and compare compatible quality settings. |
| Package and license | The Linux prefix installs selected project code and relies on distro Qt, SDL, FFmpeg, OpenSSL, X11 and PulseAudio. shadPS4, RetroArch cores and the external streaming experiments retain separate provenance and terms. | Verify patched distro packages, plugin/linkage and transitive licenses for a chosen distribution. Produce a package-level SBOM, rebuild/license evidence and clean upgrade/rollback before release. See [dependency policy](../dependencies.md). |
| Support scope | Linux loopback Qt, Windows/macOS build smoke, historical mobile/TV designs and distinct native/emulation/hybrid ledgers. | Validate SteamOS/Deck and real mobile/TV packages and devices before raising their status. Keep native PS5/Xbox research on the documented vendor route. |

The repository Standard security scan covered the original PR #61 checkout
and reported one low-severity session availability finding. Phase 7A changes
the affected lock and tests the peer-session behavior. The managed diff scan
could not resolve the checkout. The manual diff review and applicable CI
covered PR #61, and dependency investigation and device/decoder qualification
remain open. No public service was exposed.

The Linux CI snapshot used FFmpeg `7:6.1.1-3ubuntu5` and OpenSSL
`3.0.13-0ubuntu3.16`. The FFmpeg version predates fixes in the Ubuntu 24.04
security notices [USN-8671-1](https://ubuntu.com/security/notices/USN-8671-1)
and [USN-8915-1](https://ubuntu.com/security/notices/USN-8915-1). Those notices
establish a package maintenance gap. Reachability of each affected codec or
filter through AnyDualPlay's narrow JPEG/PCM path requires separate review.
The observed OpenSSL version is newer than the Noble fix in
[USN-8625-1](https://ubuntu.com/security/notices/USN-8625-1). The GitHub
dependency graph contained two Actions and the repository entry, and the CI
distro package inventory supplies additional version evidence. These checks
leave the release SBOM and complete advisory reconciliation outstanding.

## Sunshine, Moonlight and Wolf

| Integration | Decision |
| --- | --- |
| Sunshine with Moonlight Qt | Useful as an external single-stream baseline. Phase 5 verified PIN pairing, authorization and software H.264 playback on an owned loopback display. Compare latency, cadence, CPU and bandwidth using the same workload and quality target. Sunshine's upstream guidance discourages multiple instances. Keep existing session ownership and lifecycle even if it provides a future media transport. See [Sunshine documentation](https://docs.lizardbyte.dev/projects/sunshine/latest/md_docs_2getting__started.html) and [Moonlight Qt](https://github.com/moonlight-stream/moonlight-qt). |
| Moonlight as a client | A useful comparison for decode and controller behavior against a compatible upstream host. AnyDualPlay's TLS/MJPEG protocol uses a separate contract. Evaluate interoperability and licensing before replacing its shared Qt client. |
| Wolf with Moonlight | Strongest upstream candidate for multiple virtual desktops. Phase 5 observed device prerequisites and lacked a render node. The upstream quickstart grants substantial container and device authority. Require a disposable GPU host, narrowly scoped privileges, verified isolation and explicit permission review before deployment. See the [Wolf quickstart](https://games-on-whales.github.io/wolf/stable/user/quickstart.html) and [project repository](https://github.com/games-on-whales/wolf). |

Run the three implementations as external tools when qualified. Keep their
versions, licenses, signals and results separate. None of the historical
upstream results accepts AnyDualPlay's physical release criteria.

## Release evaluation and proposed sequence

The original [gate](../phase-2/gates.json) still requires the local engine and
all six outstanding criteria. `python3 -m core.release_gate --feature v0.1`
must return exit 2 while any criterion remains unmet.

| Required criterion | Blocking evidence |
| --- | --- |
| Physical interactive routes | Two actual authorized host/client routes concurrently controlled and visibly isolated. |
| GPU hardware enforcement | Positive device allocation and physical under/over-budget behavior under contention. |
| Physical controller ownership | Two physical controllers, exclusive ownership, denial, hotplug, reassignment and cleanup. |
| Physical audio and synchronization | Per-session physical outputs, bleed control and measured A/V offset and jitter. |
| End-to-end video measurements | Recorded resolution, FPS, frame drops and latency distributions through the physical displays. |
| Game-save integration | Two profiles create and restore real game state with wrong-owner denial and failure recovery. |

The [collaborator protocol](hardware-protocol.md) and its
[result template](result-template.json) give each blocker an explicit test
procedure and evidence format. Suggested order after further authorization:

1. **M047** — connect the Linux workload/media path to enforced OS resources and
   per-game save handling. This provides the route that physical tests must exercise.
2. **M048** — run the private physical campaign on that route and collect
   controller, hardware resource, A/V and game-save evidence.
3. **M049** — qualify maintained media and transport dependencies. Compare
   Sunshine/Moonlight and Wolf on the same hardware. Close network, decoder
   and dependency review gaps before expanding access.
4. **M050** — qualify installation, update, rollback, failure recovery and
   uninstallation using the selected versioned Linux package.
5. **M051** — review all evidence independently and record the release decision.
   Publication requires explicit owner authorization.
