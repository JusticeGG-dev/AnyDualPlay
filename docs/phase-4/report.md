# Phase 4 M024–M032 — shared native client increment

2026-11-29. Research / pre-alpha. PR #44. **Phase 4 is partial; no platform release,
v0.1 acceptance or Phase 5 authorization is claimed.** [Explicit authorization](authorization.json)
permits this increment while every previous physical/media/Internet criterion is
retained. A build or virtual controller does not prove real-device compatibility.

## PR #36 review and protected integration

The owner authorized technical/security review and conditional merge. Review
covered TLS trust, one-use pairing, session grant binding, sequence/epoch/revoke
semantics, untrusted media bounds, cleanup and CI privilege boundaries. A blocking
client defect was found: dimensions were checked after invoking native JPEG decode.
Commits `d428f3f` and `2a93c49` add pre-decode bounded JPEG segment/SOF validation,
reject duplicate frame headers and constrain FFmpeg single allocations to 16 MiB.
Regression inputs are rejected before native decoder invocation. FFmpeg remains
the decoder; this metadata guard is not a replacement codec or complete sandbox.

Final reviewed head `2a93c499658f44a07d592ae3b8e6b0a64f003a93` passed all five
[controlled jobs, 56/56 host-suite tests](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46209272713).
Normal protected merge produced `a808cb55dc2aa3846994eeb7df0b89be28e24b54`;
[post-merge main CI 46209633167](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46209633167)
passed. Required strict foundation/conversation checks and force-push/deletion
restrictions were unchanged. No independent maintainer approval was invented.
The integrated scan tool could not resolve the valid local worktree; no completed
automated security scan is claimed. Manual review plus negative/runtime checks
supports only the existing loopback lab scope, not public hostile-client exposure.

## Decision: one SDK, one app, two layouts

[Research and immutable upstream observations](../../research/phase-4-client-stack.md)
compare Rust, C++, Qt, Flutter, Tauri, SDL2 and the Wolf/Sunshine/Moonlight ecosystem.
Select C++17 with Qt 6 for shared async TLS/networking, metadata-bounded JPEG decode,
widgets and accessibility; SDL2 supplies mature audio and game-controller APIs.
No new crypto, image codec, resampler or GameStream protocol is written.

`clients/shared` builds the `anydualplay_client` library and one `anydualplay`
executable. The shell has desktop and TV layouts using the same transport,
authorization, media, lifecycle and controller code. It applies the approved
brand tokens/icon, large TV targets, visible focus and the M006 pair/input-off,
disconnect/reconnect and confirmed end-access states. A real audio-output selector
uses actual enumerated outputs. The GUI exposes no fake Wolf/Moonlight connection,
unavailable hardware-quality setting or sample pairing credential.

The installed CMake SDK is consumed by a separate tiny compiled application,
not just referenced from the same build. Native Qt tests exercise incremental
multipart boundaries, malformed size/header rejection, fixed JPEG viewport bounds,
URL scope and bearer-header syntax. SDL source fallback is immutable/archive-hashed;
Qt/runtime libraries retain their own licenses and remain outside owned Apache code.
[Dependency/license gate](../dependencies.md). No store bundle or copyleft/patent
clearance follows from experiment-only dynamic linking/source builds.

## Real host/client behavior

The SDK reuses the existing loopback TLS lab protocol and SessionEngine host.
One-use operator approval grants only the selected host session. Requests never
select a peer's process, display, audio device or file. Standard TLS verifies the
out-of-band certificate; redirects/proxies/public addresses are not accepted.
Input remains the lab's explicit sequenced Space key. SDL D-pad/A/B handles native
focus/activation/disconnect; full analog/gamepad forwarding is not implemented.

Qt decodes actual host JPEGs to images displayed by the widget. PCM is sent to an
actual SDL output, with a bounded 400 ms queue and explicit drop accounting. Native
output capture verifies the expected tone at separate private desktop/TV sinks;
no ambient microphone/speaker is used. Tone pitch is measured from median periods
between positive crossings in active windows; counting crossings across silence
would confuse gaps with a pitch change. Carrier verification is not a continuity,
audio-quality or A/V synchronization test. Queue loss is retained and shown in the
GUI; it is not converted into successful audio acceptance.

Device negotiation happens before requesting media, rather than blocking inside
the first receive callback. Disconnect invalidates pending callbacks, stops local
input/audio and retains the grant for reconnect. Fresh reconnect epochs and another
real input are exercised. End access opens an actual confirmation dialog: Cancel
preserves access; confirmation calls the host self-revocation endpoint and clears
local permission. The host registry is checked to confirm grant removal. The peer
workload/frame remains unchanged throughout. Keys/codes/tokens are never retained
in evidence or argv; the code field is cleared after pairing.

Normal GUI mode requests consecutive bounded segments until disconnect, revoke
or expiry. Automated evidence intentionally uses two bounded rounds to audit the
lifecycle, not an indefinite unattended run. The interactive
`python3 -m streaming.local_host --duration 120` wrapper starts only owned private
Linux displays/audio and a loopback listener. The local operator types `approve
alpha`/`approve beta`, copies URL/certificate/code to the app, and can revoke or
quit. The host expires within at most 300 seconds. Its credential output is an
intentional private operator display and must not be captured in CI artifacts.
An actual CLI replay pairs, reads a frame, sends input, revokes and checks denial.

## What is and is not accepted by platform

[Issue/acceptance ledger](acceptance.json) keeps all nine missions partial/blocked:

| Mission | Current evidence scope | Remaining acceptance |
| --- | --- | --- |
| M024 / #45 Windows | Same SDK/app build and offscreen native UI/parser/SDL-virtual smoke | Actual Linux-host A/V on Windows, hardware decode/input, installer/signing |
| M025 / #46 macOS | Same source in Intel/Apple Silicon CI build/UI smoke | Real host media on Mac devices, hardware playback, signing/notarization |
| M026 / #47 Linux | Real paired GUI image/audio/input, installed SDK consumer, reconnect/revoke and virtual navigation | Physical playback/input/GPU, audio continuity/quality, broader packaging |
| M027 / #48 SteamOS/Steam Machine | Linux reuse architecture | No actual SteamOS runtime/device/compositor/GPU validation |
| M028 / #49 Steam Deck | Common Linux/SDL path | No actual Deck/Steam Input/suspend/power/hardware evidence |
| M029 / #50 Android | Port feasibility only | No APK/runtime; JNI/lifecycle/input/audio-focus/mobile layout and packaging pending |
| M030 / #51 iOS | Shared-core/native-wrapper feasibility only | No iOS runtime; touch/lifecycle/signing/device and licensing review pending |
| M031 / #52 Android TV | Actual common TV UI on Linux, virtual SDL navigation | No Android TV package/install, physical remote or hardware decoder proof |
| M032 / #53 Samsung/LG/Apple TV | Separate Tizen/webOS/tvOS feasibility boundaries | No TV-specific port/package/device/store validation |

The Linux TV layout is not an Android TV, Tizen, webOS or tvOS binary. Larger
widgets do not increase source resolution: the owned stream remains **320×200**.
Hardware decode is not established by native QImage software decode. SteamOS/Deck
support cannot be inferred from Ubuntu. Windows/macOS smoke is narrower than the
actual Linux media replay. No nine decorative or nonfunctional app scaffolds were
created to imply coverage.

## Reproduce and inspect

[Shared SDK/client instructions](../../clients/shared/README.md) give dependency,
build, test, install, native host and private pairing commands. Build at most two
jobs on the disposable runner. The owner's Mac has no Qt toolchain installed and
reported memory-pressure warning; no heavy install/build, VM or media trial ran
there. All C++ compilation/GUI/media trials run on disposable CI. No important
Debian host, console change, hardware purchase, paid account or service is used.

## Verified evidence

[Controlled run 46212733226](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46212733226)
finished successfully at source `cba012cf8e045c45c92227f278344ddf077a3e9c`:
eight jobs passed; the Phase 3 isolated-network job was intentionally skipped by
its explicit branch allowlist. This increment does not rerun or extend Internet
acceptance. Linux root-enforcement suite: **57 tests, zero skips**; ordinary Linux:
57 tests with five privileged skips; local/foundation: 57 with ten Linux/privilege
skips. Native SDK on Linux, Windows, macOS Intel and macOS Apple Silicon: five
behavior tests plus setup/cleanup passed on each platform. Linux also compiled and
ran an independent installed-SDK consumer and the real interactive-host CLI replay.

[Durable evidence bundle](../../experiments/evidence/phase-4/run.json) records
source, jobs, raw native JSON, platform smoke/test logs, package versions, actual
rendered screenshots and SHA256SUMS. Full dependency copyright inventory remains
in the CI artifact (14-day retention); important measurements are committed.

| Short Linux replay | Desktop | TV layout |
| --- | ---: | ---: |
| First decoded frame after media request | 51.42 ms | 50.19 ms |
| Observed receive/decode video rate | 24.35 FPS | 24.46 FPS |
| Frames in first bounded segment | 30 | 30 |
| PCM received and enqueued | 96,000 bytes | 96,000 bytes |
| Explicit queue drops / remaining bytes | 0 / 0 | 0 / 0 |
| Private output carrier, expected 440 / 880 Hz | 440.37 Hz | 872.73 Hz |

Both modes rendered real host images, acknowledged input before and after
reconnect, disabled input on disconnect/revoke, preserved access on Cancel and
confirmed host-side grant removal after End access. The other session's frame
remained unchanged. Two host sessions ran concurrently; the two client GUI replays
were sequential. Cleanup reported zero errors and empty resource reservations.
These are short software-loopback measurements, not input-to-photon latency,
continuous synchronized playback, simultaneous native clients or device benchmarks.

An earlier replay exposed startup queue drops. Device opening was moved before
media requests; the remaining burst was traced to the private PulseAudio null-sink
clock horizon. Upstream's [module-null-sink.c](https://github.com/pulseaudio/pulseaudio/blob/v16.1/src/modules/module-null-sink.c)
uses a 2-second default block horizon and a 50 ms horizon with `norewinds=1`.
Only the experiment's owned private sinks use that flag; no personal/system audio
configuration changed. The final replay requires zero explicit queue drops and
passes. Carrier detection still cannot establish continuity, physical playback
quality or A/V synchronization.

## Remaining engineering and release gates

Wolf is a strong multi-session host candidate, but its documented Docker socket,
host networking and /dev/dri/uinput/uhid integration need an available authorized
host and a reviewed backend mapping. It was not deployed or benchmarked. Sunshine/
Moonlight already provide mature native media/input, but their GameStream protocol
is different from this lab adapter. Moonlight/common-c GPL code is not copied into
an Apache-only binary; a licensing/transport integration decision remains explicit.
No speculative comparative performance is advertised.

A public service, remote Internet compatibility, hardware decode, physical
controllers/speakers and game compatibility remain gated. The final short replay has zero explicit audio queue loss; longer startup and
continuity tests remain required, and carrier detection does not waive them. Higher real resolution, longer runs, clock/A/V
sync, loss/jitter, power/suspend and device-specific playback tests remain required.
M001 stays partial; prior ledgers/feature mappings are preserved exactly. The
v0.1 gate remains failing. Phase 5 requires a new explicit owner authorization.
