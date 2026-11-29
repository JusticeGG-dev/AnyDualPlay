# Phase 5 — MultiPlay and Performance

Recorded on 2026-11-29. Research / pre-alpha. The [owner authorization](authorization.json)
covers M033–M038. The [mission ledger](acceptance.json) records the verified
scope and open conditions. Phase 6 requires explicit authorization.

## Reproduction and environment

The main [controlled GitHub Actions run](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46276492112)
used public-repository standard Ubuntu 24.04 x86-64 hosted runners. The executed
source revision was `cb61d9de1fe5f5026377a54e708ea42e63a8aced`. The
[raw records and SHA-256 checksums](../../experiments/evidence/phase-5) contain
the kernel, package versions, elapsed times, failure records and cleanup outcomes.
Trials used disposable software displays, disposable local audio, and numeric
IPv4 loopback. Runtime work ran on standard hosted CI at zero expense. The
owner's server, consoles and Mac were outside the runtime trials.

The [workflow](../../.github/workflows/ci.yml) specifies the packages and runs the
unprivileged media trial. Root and network-namespace tests are manual dispatches
from the reviewed experiment branch. From the checked-out repository on an
authorized disposable Ubuntu system with those dependencies:

```sh
python3 -m streaming.multiplay_trial --output work/phase5-multiplay --source-revision "$(git rev-parse HEAD)"
sudo python3 -m platforms.linux.host.multiplay_trial --output work/phase5-systemd --source-revision "$(git rev-parse HEAD)"
sh tools/phase5_upstream_lab.sh work/phase5-upstream
python3 -m core.release_gate --feature v0.1
(cd experiments/evidence/phase-5 && sha256sum -c SHA256SUMS)
```

The trials refuse unsupported execution contexts. The root controller starts
only the repository's owned X11 workloads. Its service scopes retain
`DynamicUser`, `PrivateDevices`, `NoNewPrivileges`, process-count limits and
automatic teardown. The loopback service is a lab transport.
The systemd and upstream commands write a sanitized result and exit nonzero
when admission remains blocked or the expected playback is unverified.

## M033 — Independent sessions

The existing engine and TLS pairing, epoch and revocation model route to a
variable number of owned X11 sessions. Display and audio slots have unique
identities, with the original two preserved for older experiments. The
interactive `streaming.local_host --sessions` path permits one through four.
Controller slots have an explicit safety ceiling of 16 while each experiment
sets a smaller host-appropriate cap. Five or more simultaneous sessions remain
unmeasured. TLS handshakes, media cache and work queues remain bounded. Frame
encoding and audio capture occur before the final authorization check and the
wire write.

| Private HTTPS MJPEG/PCM | Three sessions | Four sessions |
| --- | ---: | ---: |
| Concurrent client windows overlapped | 1.050 s | 1.174 s |
| Video frames / PCM chunks per client | 10 / 10 | 10 / 10 |
| PCM per client | 96,000 bytes | 96,000 bytes |
| Input request to changed decoded frame | 81.59–84.59 ms | 78.76–84.64 ms |
| First decoded frame after stream request | 80.46–90.99 ms | 91.37–93.14 ms |
| Observed receive/decode rate | 9.11–9.52 FPS | 8.51–8.52 FPS |

The client confirmed a distinct framebuffer and PCM tone for each slot, isolated
input changes, denial above capacity and peer survival after one grant was
revoked. Reservations and backend entries emptied after both trials. These
request-to-decode timings use separate local client instances in a Python
process. Measure physical input-to-photon latency and multiple live Qt clients
separately.

## M034, M036 and M037 — Resource allocation and profiles

The real host trial exercised four concurrently active, distinct systemd cgroups.
It applied the profiles to a live worker, read back kernel values, and confirmed
the workload remained available. CPU percentages are percentages of one core.
Weight is a kernel scheduling share among peers under contention.

| Profile | CPU quota | CPU weight | RAM hard limit | Result |
| --- | ---: | ---: | ---: | --- |
| Eco | 15% | 60 | 192 MiB | Live kernel readback |
| Balanced | 20% | 100 | 256 MiB | Initial and restored kernel readback |
| Performance | 40% | 200 | 320 MiB | Live kernel readback |
| Experimental | 50% | 200 | 384 MiB | Both missing-opt-in and missing-sensor rejection observed |

The engine retains the maximum of old and proposed CPU/memory budgets during
live changes. The controller checks reserved capacity and current memory,
applies `CPUQuota`, `CPUWeight`, `MemoryHigh`, and `MemoryMax` through systemd,
and reads kernel files back. A failed write is rolled back. Uncertain rollback
revokes the affected routing and keeps the reservation until cleanup, exercised
by the policy regression. The runtime trial proved capacity denial, refusal of
an unsafe memory decrease, and fresh replacement state after targeted teardown.

The four-worker lab reserves 20% of a CPU core and an additional 256 MiB above
the baseline 512 MiB memory headroom. New admissions and increases consult
kernel `full avg10` memory/IO pressure and recognized CPU thermal zones; a
reading 10 °C from a hot or critical trip point blocks growth. The pressure
threshold remains 2%. The exact-source run deferred admission eight times and
resumed after measured pressure fell. A separate
[runner with prolonged pressure](../../experiments/evidence/phase-5/systemd-pressure-blocked.json)
declined the run and cleaned up. The host exposed no recognized CPU thermal
sensor. Keep physical thermal, electrical, sustained-saturation and runtime
throttling qualification open. Experimental preserves every existing kernel OS
control and requires explicit opt-in plus readable thermal and pressure telemetry.

The hardware inventory reads real DRM metadata, validates the device identity,
and recognizes Intel i915/xe and AMD amdgpu as VA-API candidates. A disposable
non-root host with an authorized candidate can run the same multiplay command
with `--render-device /dev/dri/renderD128` to attempt one bounded H.264 native
encode and one software decode. The runner reported no DRM render node. GPU
encode, decode, scheduler isolation and hardware quotas remain open gates.

## Codec and upstream experiments

Three and four concurrent FFmpeg pipelines captured X11 and separate PulseAudio
monitor routes, kept one software encoder open per session, wrote H.264/AAC
Matroska and decoded both tracks. Each of the seven outputs had **120 decoded
frames at 640×480 and a nominal cadence of 24 FPS** for five seconds. Maximum
video timestamp gap was 42 ms. Audio packet PTS started 21 ms before video and
ended 23–40 ms after the final video packet across the four-session trial.
These are encoded-track timestamp observations. The PCM came from owned tone
sources, and the test has no common physical A/V sync event. Frame digests
include repeated output from mostly static displays. Measure sustained
continuity under motion, physical A/V sync, network latency and hardware
playback separately.

The H.264/AAC benchmark measured its own local codec path. The pre-alpha
Qt/Python lab protocol continues to use MJPEG/PCM.

| Upstream | Reproducible outcome |
| --- | --- |
| Wolf v2026.11 | Observed `uinput` and `uhid`. The runner exposed no DRM render node. The experiment leaves Wolf and the container daemon untouched. |
| Sunshine v2026.914.233613 / Moonlight Qt v6.2.0 | Verified official AppImage digests, Sunshine's TLS configuration API, PIN pairing, saved Moonlight trust, app discovery, and software H.264 playback on the private virtual display. |

The [successful isolated replay](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46277743057)
ran from source `09992f839e906124445c93977bd91045f33f4ca9`. Both upstreams logged
matching video session indicators and the renderer showed 63,676 pixels within
the known owned frame's color range. The 10.85 seconds from client launch to
that observation include application discovery and startup. The
[prior playback attempt](../../experiments/evidence/phase-5/upstreams-playback-attempt.json)
retains the case where pairing worked and playback was unverified. This replay
records one software stream on one private loopback host/client pair. Quality
comparisons, upstream concurrency, physical playback and device enforcement
remain open.

Wolf's [upstream installation requirements](https://games-on-whales.github.io/wolf/stable/user/quickstart.html)
include device and container access. The [Sunshine configuration reference](https://docs.lizardbyte.dev/projects/sunshine/latest/md_docs_2configuration.html)
documents software encode and loopback binding. [Moonlight Qt](https://github.com/moonlight-stream/moonlight-qt)
is an external GameStream client. The test imports no third-party source, grants
no device privileges and forwards no services.

## M035 and M038 — Games and multiplayer

The [generated compatibility observations](games.json) are tied to package
versions, a kernel, a source revision and the raw trial. XBill and XMahjongg
rendered on separate X displays and both games stayed alive during all concurrent
encodes. XGalaga was observed rendering and then exiting with signal 11 in an
earlier [recorded trial](../../experiments/evidence/phase-5/multiplay-xgalaga.json).
Retain both successful and failed observations when comparing configurations.

The four-session run verified two Freeciv GTK clients in separate X11 sessions
established connections to one server listening only on `127.0.0.1`, then
confirmed the server started the match. LAN announcement was disabled. Match
start is the recorded multiplayer scope. Player turns, client recovery,
physical controls and save/restore need additional evidence.

The catalog can be regenerated from exact runner records:

```sh
python3 -m tools.phase5_game_catalog experiments/evidence/phase-5/multiplay.json experiments/evidence/phase-5/multiplay-xgalaga.json
```

## Release gate

The [existing v0.1 evaluator](../phase-2/gates.json) still returns blocked with
six unmet criteria: physical interactive routes, GPU hardware enforcement,
physical controller ownership, physical audio and synchronization, end-to-end
video measurements, and game save integration. All earlier mission ledgers and
feature gates remain mandatory. Keep Internet exposure, platform acceptance and
physical validation subject to their existing evidence and review requirements.
