# Dependency and licensing gate

No production runtime stack has been selected. Current model/tests use Python's
standard library only. CI's pinned checkout action is listed in THIRD_PARTY_NOTICES.md.

Before inclusion, record for each direct and transitive dependency:

- Exact version or immutable revision and official upstream URL.
- SPDX license identifier, full license/notice obligations, and modifications.
- Compatibility with intended Apache-2.0 distribution, including linking and assets.
- Maintenance/security status, known vulnerabilities, and update owner.
- Codec patent, platform SDK, export, trademark, and redistribution constraints.
- Reviewer decision and date. Uncertain cases remain blocked pending review.

No restricted SDK, proprietary firmware, keys, or unlicensed research artifacts
may be included. “Open source” alone is insufficient evidence of compatibility.
Research references do not become approved dependencies by being linked.

## Mission 001 experiment-only decision (2026-11-28)

The agent reviewed the public API and license scope and selected Ubuntu's signed
archive packages for an isolated headless CI experiment. No third-party source,
binary, font or asset is vendored or redistributed. Production adoption remains
pending. Exact installed revisions and full system dependency inventory are
recorded by `dpkg-query -W` in each CI artifact; the archive is mutable, so replay
on another date may resolve different patched revisions. The run inventory, not
a guessed upstream release, is authoritative for executed versions.

| Item | Upstream / license scope | Decision and obligation |
| --- | --- | --- |
| Xvfb, xauth, libX11, libXtst | X.Org, permissive MIT/X11 family; installed package copyright files retained in CI | Experiment only; use distro security updates; retain notices if redistributed |
| libXext/libXi/libxcb and X server/font/system libraries | Transitive archive packages; exact installed set in artifact, component-specific licenses | System dependencies only; no production redistribution approved |
| C compiler, libc, Python | Ubuntu build/runtime tools, GCC GPL with runtime exceptions, glibc LGPL, Python PSF | Compile owned source; no compiler/runtime vendoring |
| actions/upload-artifact | MIT; ea165f8d65b6e75b540449e92b4886f43607fa02 (v4.6.2) | Official pinned CI helper; no access to authority files |

Sources: [X.Org license policy](https://www.x.org/releases/current/doc/xorg-docs/License.html),
[X.Org upstream](https://gitlab.freedesktop.org/xorg),
[Ubuntu security notices](https://ubuntu.com/security/notices),
[artifact action license and source](https://github.com/actions/upload-artifact/tree/ea165f8d65b6e75b540449e92b4886f43607fa02).
No codec, patent-bearing media stack or restricted SDK is introduced. This is not
a completed vulnerability scan or full production transitive-license approval.
CI maintainer owns updates; a production proposal must review every shipped
component's exact notices, current advisories and linkage separately.

## Mission 002 external host service manager

Ubuntu systemd is used as an external experiment tool, not a vendored or linked
production dependency. Its core is LGPL-2.1-or-later, with component-specific
licenses; full distro notices govern each installed component. The host artifact
records `systemctl --version` and exact installed package revisions. No new action
or codec is introduced. Root host integration is manual-dispatch-only, with no
repository secrets and no automatic elevated PR-code execution. Review scope and
upstream sources are in experiments/mission-002-linux-host.md. Production adoption,
redistribution and a comprehensive current-advisory scan remain unapproved.

## M001-B nested display experiment

Xephyr (`xserver-xephyr`) is another X.Org server component under the same
experiment-only decision above. Its distro revision is preserved with the
M001-B evidence; no server code is vendored. It enables an optional nested local
display, not GPU/codec adoption. Upstream: [Xephyr](https://wiki.freedesktop.org/Software/Xephyr/).

## Phase 3 isolated streaming experiment (2026-11-29)

Decision: use Ubuntu signed-archive FFmpeg/PulseAudio binaries as external tools
only, with no vendoring/linking/redistribution; retain complete distro inventory,
build configuration and installed copyright notices in the run artifact. Exact
executed versions are the artifact versions, not upstream HEAD. No production
runtime/license or public-service approval follows. CI maintainer owns updates;
package advisories require a fresh review before production exposure.

- [FFmpeg](https://ffmpeg.org/legal.html): LGPL-2.1-or-later base; enabled GPL
  components change the applicable binary license. The executed build confirms
  `--enable-gpl`; its retained build/component notices govern the actual binary. MJPEG/PCM avoid introducing
  H.264/HEVC adoption; this is not a comprehensive patent clearance.
- PulseAudio: external private Unix daemon/null sinks; component-specific LGPL
  notices retained. No ambient audio socket, physical microphone/speaker or host
  configuration is used. OpenSSL/Python provide standard TLS; no new cryptography.
- [XBill](https://sources.debian.org/copyright/license/xbill/2.1-10/): GPL-2.0-or-later;
  [XGalaga](https://sources.debian.org/copyright/license/xgalaga/2.1.1.0-6/):
  GPL-2.0-or-later with Expat/ISC components. External distro games only; no game
  code/assets or game screenshots redistributed in the repository.

Sunshine, Moonlight, GStreamer/WebRTC and Wolf were investigated before selecting
this thin lab adapter; [decision and immutable source observations](../research/phase-3-stack.md).
Apache-2.0 still covers only owned source. No GPL dependency is relicensed here.

## Phase 4 shared native client experiment

Qt 6 Core/Network/Gui/Widgets/Test and SDL2 are external experiment tools
and dynamically linked libraries; exact distro/build versions and component
notices must be retained. Qt modules used here require LGPLv3/GPL/commercial terms;
our source remains Apache-2.0 and no Qt binary/source is committed. Redistribution
requires the applicable notices, library replacement/relinking rights and all
third-party terms; no production bundle or store licensing approval is implied.
SDL2 is Zlib; optional build fallback is SDL2-2.30.12 official archive with verified
SHA256 ac356ea55e8b9dd0b2d1fa27da40ef7e238267ccf9324704850d5d47375b48ea.
CMake/Ninja are build tools only. No Moonlight GPL code is linked/copied; the
[architecture decision](../research/phase-4-client-stack.md) preserves that boundary.

## Phase 5 private multiplay and codec experiments

XBill, XMahjongg, XGalaga and Freeciv run as external Ubuntu packages in the
disposable lab. The [executed inventory and game catalog](phase-5/report.md)
record the actual distro builds. Refer to [XMahjongg's package notices](https://sources.debian.org/src/xmahjongg/3.7-5/debian/copyright/)
and [Freeciv's terms](https://github.com/freeciv/freeciv/blob/S3_1/COPYING) for
those binaries. Project artifacts contain owned source and sanitized numeric
observations. FFmpeg's externally installed libx264 encoder
and AAC codec are used only for the local H.264 benchmark. Any product adoption
requires a separate codec, packaging and patent review.

The isolated upstream harness verifies SHA-256 digests for official Sunshine
and Moonlight AppImages before extracting them on a disposable runner. Their
original terms apply, and project source is not linked to these executables.
No Wolf container, host device permissions or container daemon are provisioned.

## Phase 6 owned emulator probes

The disposable Linux lab runs Ubuntu's external RetroArch (GPL-3.0),
mGBA (MPL-2.0), and Gambatte (GPL-2.0) packages. Their package terms and
dependency notices apply. AnyDualPlay launches these via the CLI and uses
its existing X11/PulseAudio protocol. No external core source is linked or
bundled by this project.

The separate CPU probe uses the official shadPS4 v.0.21.0 Linux SDL AppImage
(GPL-2.0 repository metadata), pinned by SHA-256 in the CI workflow. Mesa
Vulkan and Xvfb are host dependencies. Upstream software stays external.
See the [pinned research inventory](../research/phase-6-console-feasibility.md#compatibility-runtime-inventory)
for scope, source and license details.
