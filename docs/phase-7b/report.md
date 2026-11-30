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

The local operator can enter `endpoint 1`, `approve 1`, `revoke 1`,
`save 1`, `restore 1`, `restart 1` and `quit`. Commands use a one-based
slot index. Select the approved worker's public certificate and endpoint
in the existing Qt client. An unprivileged GUI may need a local copy of the
public certificate through the operator. The [private connection procedure](private-connection.md)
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
include the software regressions and dependency qualification. The
privileged jobs are explicitly dispatched against the reviewed branch.
They verify two and four concurrent loopback sessions, direct kernel
CPU/RAM limit and process membership readback, separate unprivileged
users, targeted revocation, bounded service cleanup and native save
recovery. The experimental 1280×720, 30 FPS capture uses persistent
H.264/AAC encoders within the workload cgroups. That local path writes
bounded containers for software decoding and timestamp measurement.
The existing Qt-compatible network path remains bounded MJPEG/PCM.

## Independent M049 dependency work

A digest-pinned Debian 13 software container runs on a standard hosted
runner with networking disabled during the test. It obtains its packages
from signed Debian apt repositories. The container verifies that the
installed FFmpeg matches or exceeds Debian's `7:7.1.5-0+deb13u1` security
floor and runs the existing real loopback encode and decode. It retains
the actual package inventory, origins, compiler configuration and
copyright texts. The dependency result applies to this container and
software path. Systemd enforcement is tested separately on hosted Ubuntu.

Ubuntu 24.04's original Phase 7A FFmpeg package predates the Noble
fix in [USN-8915-1](https://ubuntu.com/security/notices/USN-8915-1).
Debian documents the fixed Trixie versions in
[DSA-6268-1](https://security-tracker.debian.org/tracker/DSA-6268-1)
and [DSA-6361-1](https://security-tracker.debian.org/tracker/DSA-6361-1).
Consult the [current Debian tracker](https://security-tracker.debian.org/tracker/source-package/ffmpeg)
for outstanding or newer issues before choosing a shipping package. An
approved distribution still needs its full dependency and advisory review.

The build consumes FFmpeg as an external distro executable. FFmpeg and
its enabled libraries have their own [license and redistribution terms](https://ffmpeg.org/legal.html).
The persistent benchmark invokes distro libx264 software encoding.
Freeciv is a separate [GPL project](https://github.com/freeciv/freeciv);
the adapter ships project-owned integration code and uses the installed
game server. Recheck licenses, enabled components and codec distribution
conditions for a versioned installer. The candidate contains no third-party
binary redistribution.

## Acceptance gates

The [numbering cross-reference](mission-numbering.md) accounts for legacy
IDs and preserves the website, public documentation, plugin and contributor
goals. M048, M050 and M051 remain outside this authorization. The
[release gate](../phase-2/gates.json) still requires physical interactive
routes, GPU hardware enforcement, physical controller ownership, physical
audio and sync, end-to-end video measurements and game-save integration.
The owned Freeciv result advances scoped saves evidence. Full acceptance
still needs real game profiles and the required failure/ownership coverage.
Hardware, physical private devices and publication remain pending.
