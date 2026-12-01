# Phase 7C hardware qualification and media

Research / pre-alpha. The [authorization](authorization.json) covers M048 and
M049. Phase 7B PR #64 was merged at
`1e374fc50ee89c4d2b344a020415c36439868f9c` after the
[submitted-head checks](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46354947757)
and [controlled two-/four-session replay](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46354942938).
[Post-merge verification](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46642520876)
passed. The integrated worker default remains MJPEG/PCM.

## Experimental route

The two-slot profile runs one persistent lab encoder per active stream. FFmpeg
captures the owned, moving X11 fixture and its private PulseAudio monitor, then
muxes H.264 and mono AAC in MPEG-TS. The existing TLS listener sends bounded
chunks with the same per-epoch ownership and revocation checks. The SDK streams
the chunks into two bounded external decoders, publishes Qt frames and queues
decoded PCM through SDL. Legacy clients keep the existing endpoint and parser
checks for MJPEG/PCM. The H.264 route is explicit and Linux-first.

The target is 1280×720 at 30 FPS with motion for six seconds per segment.
The hosted trial requires 170 decoded frames, 90 distinct sampled frames,
at least 28.5 decoded frames per second between the first and last frame,
the expected per-session tone, zero PCM discards in the dummy SDL sink,
input acknowledgment and reconnect/revocation.
It records total segment time separately from the decoded-frame span.
This is a numerical software test. Physical endpoint timing, A/V sync and
continuous multi-hour operation require separate instrumentation.

## Controlled results

The [controlled run](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46646103094)
exercised revision `845825eea689b8d2139573d38a5ca6ca56d8e432`. Both scenarios
ran two clients concurrently, each receiving 180 decoded 1280×720 frames.
Per-client distinct sampled images ranged from 178 to 180. The SDK observed
28.79–28.91 FPS over the full request, including buffering and shutdown.
First decoded frame was 505.0–563.0 ms. Client-side inter-frame p95 was
71.6–76.8 ms. The decoded interval shows burst and drain behavior and does
not establish a steady 30-FPS display cadence.

The two AAC tones were distinguished, with 577,536–579,584 PCM bytes decoded
per measured segment and zero discards at the SDL dummy output. The earlier
[control](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46645527495)
had recorded 38,400 discarded bytes per client. The revised SDL queue keeps
an explicit 76,800-byte ceiling for the experimental route and uses shorter
demux probing. The original profile's buffering policy remains in effect.

Both cases observed the selected persistent encoder in each DynamicUser
cgroup and passed four cold starts per topology. The private case used
authenticated SSH on a veth pair with no default route and rejected a wrong
session TLS certificate before pairing. Both cases exercised input,
reconnect, revocation and cleanup. The measured performance
applies to a hosted software experiment with the project-owned fixture.
[Raw measurements, package inventory and checksums](../../experiments/evidence/phase-7c/README.md)
· [Mission status](acceptance.json).

## Dependency decision

- **FFmpeg CLI.** The current lab can retain its Qt and authenticated transport
  contracts, with FFmpeg outside the SDK library. The hosted build verifies a
  signed Debian 13 codec security floor, records package origins and checks
  shared-library resolution. The integrated workers and Qt decoder use the
  same staged tool. The Debian package has separate notices for FFmpeg,
  libx264 and dependent packages. This qualifies a narrow lab configuration.
- **GStreamer.** A mature alternative for typed capability negotiation,
  timestamps and integrated pipelines. Adoption would add a plugin/runtime
  matrix and migration work across the existing SDK. An experiment should
  compare latency and resource use under the same workload and account for
  every shipped plugin. [GStreamer pipeline capabilities](https://gstreamer.freedesktop.org/documentation/application-development/basics/pads.html)
- **Sunshine / Moonlight.** Keep as an external comparison under matched
  quality and workload settings. The prior single-stream comparison uses a
  different client and wire protocol. Mapping existing session ownership and
  lifecycle through it needs separate validation. [Phase 5 comparison](../phase-5/report.md)

Ubuntu Noble's cited fixes use ESM package builds. The hosted codec stage
therefore uses the Debian signed-archive version verified in the job instead
of passing the old Ubuntu FFmpeg as a maintained codec. Host systemd, X11,
PulseAudio, Qt and SDL are still host-distro components. Keep wider dependency
advisory reconciliation and distribution/license review open. Debian's
FFmpeg tracker still lists unresolved issues. The lab pins the MPEG-TS demuxer,
H.264/AAC decoder allowlist, pipe protocol, output dimensions, duration and
memory-related limits. This is a trusted-workload lab and has no general media
input or public exposure approval. [FFmpeg notices](https://ffmpeg.org/legal.html)
· [Ubuntu advisory](https://ubuntu.com/security/notices/USN-8915-1)
· [Debian tracker](https://security-tracker.debian.org/tracker/source-package/ffmpeg).

## Startup and physical scope

The display supervisor now requires an authenticated X11 connection for the
allocated display before launching the workload. It retries an expected
connection-startup failure only while the owned server remains alive. It
distinguishes a display allocation failure, authentication/readiness timeout,
early server exit and failure to draw the readiness pixel. The fault-specific
unit test covers those decisions. Historical CI failures without a detailed
startup trace are still unattributed.

Use the [hardware kit](hardware-kit.md), [private route](private-connection.md),
and [result template](result-template.json). The [Freeciv review](saves.md)
keeps M016 partial and game-save integration pending. The
[original v0.1 gate](../phase-2/gates.json) is unchanged. Current C++ and
network results are recorded with their real software scope. No physical
GPU, controller, audio, display, or end-to-end route is accepted by software
observations alone.

The [Work README and onboarding proposal](https://github.com/JusticeGG-dev/AnyDualPlay/pull/63)
can link this report after review. Evidence and release wording should remain
qualified as software-only until the separate physical criteria pass.
