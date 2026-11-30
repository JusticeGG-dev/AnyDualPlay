# Phase 7B integrated Linux host

## Scope and authorization

[Phase 7B authorization](authorization.json) covers M047 and independent
software work for M049. [PR #62](https://github.com/JusticeGG-dev/AnyDualPlay/pull/62)
was merged into main as `6394f818bc86cfa5c4328f7c10b8522793b71561`,
from head `ca7ea96f4314b7eb5ee0d0a1263a88d691c40719`. Its eleven applicable
checks passed. [The main-branch verification](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46351614072)
passed. Codex Security's managed diff tool could not resolve the checkout.
The merge used source review, the exact published CI and local checks.

## Integrated operator route

Use a disposable Linux system with systemd, cgroup v2, Xvfb, Xauth, PulseAudio,
OpenSSL, FFmpeg, Freeciv server, a C compiler and X11/XTest headers. The
standard hosted Ubuntu 24.04 job installs those packages. The example state
directory must be private and root-controlled.

```sh
sudo python3 -m platforms.linux.host.integrated --sessions 2 \
  --save-directory /var/lib/anydualplay-lab
```

The local operator can enter `endpoint 1`, `certificate 1`, `approve 1`,
`revoke 1`, `save 1`, `restore 1`, `restart 1` and `quit`. Commands use
a one-based slot index. Export the approved worker's validated public
PEM certificate and select it in the existing Qt client. The [private connection procedure](private-connection.md)
describes prepared forwarding and approval for a later test.

The root operator handles lifecycle and owner-scoped saves. A separate
unprivileged systemd service runs the probe, Xvfb, PulseAudio, FFmpeg and
the TLS listener. CPU and memory bounds apply to that service's entire
cgroup. The service binds to loopback and systemd's IP allowlist is set
to localhost. Per-session certificates and grants disappear with the
runtime. A stable supervisor identity relates an existing save directory
to its own service units and allows reconciliation after a supervisor
restart. Confirmed cleanup is required to release reservations.

Freeciv uses a real server under the same DynamicUser to create a native
save. The adapter validates its bounded compressed data and commits it
through the existing owner-bound atomic store. Restoration starts a
fresh server with the native file and checks the resulting owned
player and turn state. The interactive graphical route in this phase
streams the existing X11 probe. Freeciv save evidence applies to the
server game state.

## Measurements and evidence

[PR #64 checks](https://github.com/JusticeGG-dev/AnyDualPlay/pull/64/checks)
cover software regressions. The [explicitly dispatched runtime jobs](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46353094507)
passed on source `7c4f34624689b9d7c48d971296669b2525198f47`. The
[retained records and checksums](../../experiments/evidence/phase-7b/README.md)
contain kernel, stream, save and cleanup observations.

| Concurrent sessions | TLS media duration per session | Decoded MJPEG frames / PCM chunks per session | Median receive FPS | First decoded frame median |
| --- | ---: | ---: | ---: | ---: |
| 2 | 120.51 s | 2,430 / 810 | 20.34 | 91.03–91.05 ms |
| 4 | 121.10–121.43 s | 2,220 / 740 | 18.62–18.75 | 94.14–98.29 ms |

The jobs read back 65,000 µs CPU quota per 100,000 µs period and
640 MiB `memory.max` for each cgroup. Membership included the service,
application, Xvfb, PulseAudio, PCM generator/capture and the persistent
encoder. Each session used a different non-root UID. The peer-runtime
and peer-process permission checks denied access. CPU accounting
recorded throttled periods in every session. The four-session run
recorded 22 pressure deferrals before safe admission or replacement.
Memory peaks remained below the cap in these particular load trials.

The 1280×720 local H.264/AAC path returned 360 decoded frames in each
12-second persistent run, about 30 FPS by decoded timestamps and a
maximum video timestamp gap of 34 ms. The owned image was mostly static.
This measurement covers cgroup-contained capture and software decode
from a bounded file. The existing Qt-compatible network transport uses
320×200 MJPEG/PCM in this integrated trial.

Two distinct native Freeciv saves persisted in separate owner slots.
The harness denied a forged owner and stale-session save access, forced
a graphics process failure and recovered the first owner's player and
turn into a fresh service. The two-session case also closed and reopened
the entire supervisor before restoring the saved game. Both runs
verified targeted TLS revoke, peer continuity and final teardown.

## Independent M049 dependency work

A digest-pinned Debian 13 software container runs on a standard hosted
runner with networking disabled during the test. It obtains its packages
from signed Debian apt repositories. The container verifies that the
installed FFmpeg matches or exceeds Debian's `7:7.1.5-0+deb13u1` security
floor and runs the existing real loopback encode and decode. The same job builds the shared native Qt client against the distro
packages, runs the SDK tests and exercises its offscreen SDL smoke. It
retains package inventory, origins, FFmpeg configuration and copyright
texts. Systemd enforcement is tested separately on hosted Ubuntu.

Ubuntu 24.04's original Phase 7A FFmpeg package predates the Noble
fix in [USN-8915-1](https://ubuntu.com/security/notices/USN-8915-1).
Debian documents the fixed Trixie versions in
[DSA-6268-1](https://security-tracker.debian.org/tracker/DSA-6268-1)
and [DSA-6361-1](https://security-tracker.debian.org/tracker/DSA-6361-1).
Consult the [current Debian tracker](https://security-tracker.debian.org/tracker/source-package/ffmpeg)
for outstanding or newer issues before choosing a shipping package. An
approved distribution still needs its full dependency and advisory review.

The [dependency qualification job](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46353094507/job/141630859073)
observed the following signed archive packages. The tracker comparisons
are version-level observations at the time of review.

| Component | Tested package | Maintenance evidence |
| --- | --- | --- |
| FFmpeg and libavcodec | `7:7.1.5-0+deb13u1` | Matches the selected Debian advisory floor and passed the software loopback. [Tracker](https://security-tracker.debian.org/tracker/source-package/ffmpeg) |
| OpenSSL and libssl | `3.5.9-1~deb13u1` | Trixie archive version. TLS 1.3 pairing and wrong-trust denial were exercised. [Tracker](https://security-tracker.debian.org/tracker/source-package/openssl) |
| Xvfb | `2:21.1.16-1.3+deb13u4` | Trixie X.Org source package version. The fixture exercised software display capture. [Tracker](https://security-tracker.debian.org/tracker/source-package/xorg-server) |
| PulseAudio | `17.0+dfsg1-2+b1` | Trixie binary rebuild. The private null sinks and distinct PCM ran in the fixture. [Tracker](https://security-tracker.debian.org/tracker/source-package/pulseaudio) |
| Qt base and SDL2 | `6.8.2+dfsg-9+deb13u2`, `2.32.4+dfsg-1` | SDK tests and offscreen client smoke passed with the archive libraries. [Qt tracker](https://security-tracker.debian.org/tracker/source-package/qt6-base) and [SDL2 tracker](https://security-tracker.debian.org/tracker/source-package/libsdl2) |

The build consumes FFmpeg as an external distro executable. FFmpeg and
its enabled libraries have their own [license and redistribution terms](https://ffmpeg.org/legal.html).
The persistent benchmark invokes distro libx264 software encoding.
Freeciv is a separate [GPL project](https://github.com/freeciv/freeciv);
the adapter ships project-owned integration code and uses the installed
game server. Recheck licenses, enabled components and codec distribution
conditions for a versioned installer. The candidate contains no third-party
binary redistribution.

## Acceptance gates

The [acceptance ledger](acceptance.json) records the bounded results.
The [numbering cross-reference](mission-numbering.md) accounts for legacy
IDs and preserves the website, public documentation, plugin and contributor
goals. M048, M050 and M051 remain outside this authorization. The
[release gate](../phase-2/gates.json) still requires physical interactive
routes, GPU hardware enforcement, physical controller ownership, physical
audio and sync, end-to-end video measurements and game-save integration.
The owned Freeciv result advances scoped saves evidence. Full acceptance
still needs real game profiles and the required failure/ownership coverage.
Hardware, physical private devices and publication remain pending.
