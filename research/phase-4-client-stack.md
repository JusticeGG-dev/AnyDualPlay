# Phase 4 client architecture decision

2026-11-29, research / pre-alpha. Select **shared C++17 / Qt 6 SDK + one native
widget application with desktop/TV modes**, with SDL2 game-controller events.
Reuse SessionEngine and the existing lab protocol; no nine duplicated clients.
This is a bounded implementation decision, not universal compatibility approval.

| Candidate | License and maintenance | Architecture/performance decision |
| --- | --- | --- |
| Rust | MIT/Apache-2.0 toolchain; [official terms](https://rust-lang.org/policies/licenses/) | Good memory-safety/FFI candidate. Native hardware decoders and UI still need platform adapters. No reason to add a second core language before measuring a mature Qt multimedia path. |
| C++ / Qt 6 | [Qt LGPLv3/GPL/commercial module terms](https://doc.qt.io/qt-6/licensing.html); C++ code here is owned Apache-2.0 | Selected: native JPEG decode, SDL2 audio and asynchronous HTTPS through maintained libraries, mature desktop packaging, accessible focus. Dynamic system Qt only in Linux experiment; no LGPL Qt binary is relicensed. |
| Flutter | BSD-3-Clause framework; [official supported platform list](https://docs.flutter.dev/reference/supported-platforms) | Useful common UI, but low-latency hardware decode/controller integration still needs native plugins. TV/custom embedders are not automatic support for every TV OS. No comparative latency benchmark performed. |
| Tauri | Rust + platform WebView; Apache/MIT components, per-component review needed | Small UI shell candidate. [Runtime WebView versions differ](https://v2.tauri.app/reference/webview-versions/); device-specific media/gamepad behavior remains. It does not remove the native codec/TV problem. |
| SDL2-only C++ | Zlib; [official input API](https://wiki.libsdl.org/SDL2/SDL_JoystickAttachVirtual) | Strong rendering/input path; selected for controller events, while Qt supplies existing UI/audio/network/image libraries rather than building forms/accessibility ourselves. |

[Immutable repository observations](../docs/phase-4/upstreams.json) record exact activity dates and archival state. Activity varies by project,
particularly community TV ports; it does not certify advisories or performance.
Current online Qt documentation may describe a newer release than the executed
Ubuntu Qt; actual installed versions are authoritative for API/runtime evidence.
[Qt supported platforms](https://doc.qt.io/qt-6/supported-platforms.html) and
[Multimedia](https://doc.qt.io/qt-6/qtmultimedia-index.html) inform feasibility only.
Hardware decode remains unvalidated: native QImage JPEG is a software route, not
a claim that QAudioSink or Qt automatically provides accelerated game streaming.

## Wolf, Sunshine and Moonlight

[Wolf](https://games-on-whales.github.io/wolf/stable/) explicitly targets multiple
independent streams and on-demand virtual desktops. It is the strongest reviewed
multi-session host candidate, not a proven deployed backend here. Its
[quickstart](https://games-on-whales.github.io/wolf/stable/user/quickstart.html)
requires Docker control, host networking and device access (/dev/dri/uinput/uhid).
Do not run that privileged host configuration on the Mac or important Debian host.
A safe integration would add a reviewed Wolf backend to SessionEngine, mapping
admission, lifetime and revocation to actual Wolf sessions and reconciling which
component owns processes/resources. This adapter has not been fabricated.

Sunshine + Moonlight Qt already implement native decode, audio and controllers;
[Moonlight Qt's upstream requirements](https://github.com/moonlight-stream/moonlight-qt)
show a Qt/SDL/FFmpeg architecture worth reusing. Both it and
[moonlight-common-c](https://github.com/moonlight-stream/moonlight-common-c) use the
GPL v3 family. We do not copy/link that core into an Apache-only binary or pretend
our lab HTTPS adapter implements GameStream. An external Moonlight client with
Wolf/Sunshine is a distinct future transport/backend integration with its own
license and hardware acceptance. No comparative Wolf/Sunshine/Moonlight speed is
claimed without running the same workload/configuration.

The shared SDK boundary keeps pairing/session state, bounded media parsing,
render/audio events and input lifecycle separate from the shell. A later real
GameStream/WebRTC adapter can occupy that boundary subject to licensing and
protocol tests. No fake Moonlight/Wolf connection option is exposed.

## Platform feasibility, not support promises

Windows/macOS/Linux share one native application source. SteamOS/Steam Deck
require real Valve-device/compositor/GPU/controller checks even if a Linux build
works. Android/iOS Qt ports need their toolchains, lifecycle/input/audio adapters
and packaging/signing verification. Android TV needs an actual install and remote.
Samsung Tizen/LG webOS are separate deployment targets; the Qt desktop executable
cannot be advertised as a TV package. Apple TV/tvOS also needs a distinct verified
port and signing path. No paid store account, developer license or hardware is
purchased. The TV mode is a real common UI/input path to test on Linux, not a claim
of installation on any TV OS. Existing M001/feature/v0.1 gates remain mandatory.

## Existing mobile/TV clients worth integrating before writing more shells

[Moonlight Android](https://github.com/moonlight-stream/moonlight-android) and
[Moonlight iOS/tvOS](https://github.com/moonlight-stream/moonlight-ios) already
provide device-specific GameStream clients. Community
[LG webOS](https://github.com/mariotaku/moonlight-tv) and
[Samsung Tizen](https://github.com/OneLiberty/moonlight-chrome-tizen) ports also exist.
Their reviewed repository metadata is GPL v3 family; each runtime/store/device and
full dependency scope needs verification. Tizen's observed push date is older than
the other reviewed TV port, so do not infer equal maintenance or security coverage.
None was installed or advertised as AnyDualPlay support in this experiment.

These are concrete reuse candidates for a later real Wolf/Sunshine host adapter,
not an excuse to invent nine lab clients or reimplement native hardware decoders.
A combined GPL client distribution is a distinct licensing choice; our current
Apache-owned SDK does not relabel their code. Actual GameStream/session/permission
translation, device testing and distribution obligations remain open decisions.
