# Phase 6 console feasibility

Evidence reviewed on 2026-11-29. The objective is two independent, concurrently
running titles on one physical console, each with its own account context,
input ownership, video and audio. A functional test must show both titles
progressing continuously while each user interacts with a different title.

| Execution model | What the evidence would establish |
| --- | --- |
| Native console execution | Two titles run under the console's own platform runtime on the same physical unit. |
| Host-side emulation or compatibility layer | A separate runtime on the computer or console hosting it implements a guest ABI or hardware model. |
| Screen mirroring or Share Screen | One rendered image is reproduced on another display. |
| Platform Remote Play or Share Play | A client interacts with or views the host's selected title through the vendor's existing session. |
| Hybrid placement | Independent hosts each admit and run a workload. One console's resources remain local to that console. |

## Platform decisions

| Platform | Public route and constraints | Principal risk | Native go/no-go and required evidence |
| --- | --- | --- | --- |
| PS4 (M039) | Sony specifies Jaguar x86-64, AMD graphics and HDMI on PS4/Pro. The public partner channel is the authorized route for proprietary title development. OpenOrbis provides community tooling for software we own. shadPS4 implements a separate desktop environment for a legal guest experiment. | Public material gives no supported supervisor for independently starting two authorized titles, routing accounts/DualShock devices, or assigning GPU time, memory and capture routes. | **No-go for native implementation now.** Obtain a platform-authorized PS4 development environment and written confirmation of two foreground-equivalent title lifecycles, then measure a base or Pro unit and record precisely which model. **Go** for the scoped desktop CPU probe. |
| PS5 (M040) | Sony specifies Zen 2, RDNA 2-class graphics, 16 GB GDDR6 and HDMI 2.1 for the original model. A registered partner with an accepted game concept may be eligible for a loaned dev/test kit under Sony's terms. Remote Play and Share Play expose a host gameplay session. | A stronger GPU, controller pairing and one playable stream provide no documented reservation or independent per-title encoder API. Shared memory/thermal contention and title lifetime are unmeasured. | **No-go for native implementation now.** Verify authorization and documented multi-title execution first. Run two independently signed owned titles on an explicitly approved test kit with separate users, controller routes, media and independent suspend/stop. |
| Xbox One (M041) | Microsoft documents retail Developer Mode for deployment of owned UWP packages and a separate managed GDK/Game OS route. One/S/X hardware differs in CPU, GPU and memory. Xbox Remote Play provides access to installed console games. | Retail titles are unavailable in Developer Mode. Microsoft documents background games being suspended and terminated. GDK title resource guarantees describe a title budget and provide no public two-foreground-title contract. | **No-go for two native titles through the reviewed routes.** A future authorized UWP demo can measure one app's limits and verify foreground/background behavior on a specific One-family model. Reopen native work only with a vendor-approved scheduling and route contract. |
| Xbox Series S/X (M042) | Microsoft documents the same retail Developer Mode model and applicable UWP allocation guidance. Series S and X have different GPU and memory capacities. Quick Resume saves/switches title state. GDK GameInput exposes input access within a title process. | Quick Resume does not establish concurrent progress or simultaneous streams. UWP constraints block assumptions from hardware totals, particularly on Series S. A PS5 compatibility-layer port is a different workload class. | **No-go for two native titles through the reviewed routes.** Test Series S and X separately with authorized packages, debugger detached, independent accounts/controllers and two live samples. A managed-kit capability must be demonstrated on the exact mode and model it covers. |

Official references include [PS4 specifications](https://www.playstation.com/en-us/ps4/tech-specs/),
[PS5 hardware and audiovisual FAQ](https://blog.playstation.com/2020/11/09/ps5-the-ultimate-faq/),
[PlayStation Partners](https://partners.playstation.net/),
[SIE development hardware loan](https://sonyinteractive.com/en/blog/playstation-indies-development-hardware-loan-program/),
[PS Remote Play](https://www.playstation.com/en-us/remote-play/),
[PS4 Share Play](https://www.playstation.com/en-gb/support/games/share-play-playstation/),
[PS5 Share Play](https://www.playstation.com/en-us/support/games/ps5-share-play/),
[Xbox One-family spec sheet](https://news.xbox.com/en-us/wp-content/uploads/sites/2/Xbox_One_Spec_Sheet.pdf),
[Series S](https://www.xbox.com/en-US/consoles/xbox-series-s),
[Series X](https://www.xbox.com/en-us/consoles/xbox-series-x),
[Xbox retail Developer Mode](https://learn.microsoft.com/en-us/previous-versions/windows/uwp/xbox-apps/devkit-activation),
[UWP system allocation](https://learn.microsoft.com/en-us/previous-versions/windows/uwp/xbox-apps/system-resource-allocation),
[Xbox UWP API limitations](https://learn.microsoft.com/en-us/uwp/extension-sdks/uwp-limitations-on-xbox),
[Microsoft GDK and the Game OS](https://learn.microsoft.com/en-us/xbox/gdk/docs/gdk-dev/intro/introduction?view=gdk-2604),
[GameInput on Xbox](https://learn.microsoft.com/en-us/gaming/gdk/docs/features/common/input/overviews/input-xbox?view=gdk-2610),
[Quick Resume](https://news.xbox.com/en-us/2022/03/09/march-2022-xbox-update/),
[Xbox Remote Play](https://www.xbox.com/en-US/consoles/remote-play).

Microsoft's archived UWP guidance specifies up to 1 GB for a foreground app,
5 GB for a foreground UWP game and 128 MB for an eligible background app.
It describes four exclusive and two shared CPU cores for UWP games and limits
GPU access by app type. Its debugger exception means a debugging session cannot
verify normal foreground memory enforcement. These are platform allocations,
not tunable per-guest quotas. PlayStation's published consumer hardware totals
do not state the title-readable allocation, graphics scheduling policy or any
reusable per-title hardware encoder interface. Separate HDMI or network output,
audio capture and input assignment require API and physical verification.

## Compatibility runtime inventory

Activity refers to the observed upstream default-branch commits or published
release at review time. Compatibility statements below describe upstream scope
and architecture. AnyDualPlay's outcomes are in the [Phase 6 report](../docs/phase-6/report.md).

| Candidate | Platform, architecture and capability | Activity and license | Decision |
| --- | --- | --- | --- |
| [shadPS4](https://github.com/shadps4-emu/shadPS4/tree/11557f2eb60b3b00712c8887c30852de7615d6df) | PS4 desktop compatibility runtime, C++, x86-64 guest code and high-level OS libraries, AMD graphics translated to Vulkan, SDL frontend. Provides a direct ELF launch and separately maintained [title observations](https://github.com/shadps4-emu/shadps4-game-compatibility). | GPL-2.0 repository metadata. Release v.0.21.0 on 2026-10-30 and default-branch work observed on 2026-11-29. | CPU-only desktop guest prototype. Retain streamable PS4 sessions as disabled pending per-title A/V, input, lifecycle and budget evidence. |
| [fpPS4](https://github.com/red-prig/fpPS4/tree/04cefd43e6fddd1ab033e7980cd356d14c964905) | PS4 high-level compatibility layer in Free Pascal for Windows, with host graphics translation and title-specific coverage. | LGPL-2.1 repository metadata. Default-branch tip observed at 2024-10-01; newer repository activity does not establish a newer default-branch build. | Secondary research. No independent owned replay here. |
| [Kyty](https://github.com/InoriRus/Kyty/tree/4733b7e1c91b10554a52007903d74dc76c39a230) | Historical C++ PS4/PS5 project. Upstream describes early PS4 compatibility and PS5 homebrew scope. | MIT. Default-branch tip was 2022-10-03. | Historical baseline only. |
| [KytyPS5](https://github.com/jupade/kytyps5/tree/58ca8d1d7fd621196a60c0a2bda664f4672815d7) | C++ PS5 high-level compatibility layer for Windows/Linux, experimental macOS. Upstream mentions a third-party Xbox Series port; evidence on that host is separate from licensed PS5 execution and from multi-title play. | GPL-2.0 repository metadata. Default-branch work observed 2026-11-12. | Research only. Owned guest and fully authorized dependencies require a pinned replay before integration. |
| [AnyPS5](https://github.com/boykopovar/AnyPS5/tree/6f6f6c8e6b22276f783cbb451b444b70620abad7) | PS5 executable porting/translation to Linux or Windows, with host-side API replacements. The output runs on the PC host. | GPL-2.0 repository metadata. v0.1.5 on 2026-11-11 and default-branch work observed 2026-11-29. | Research only. General compatibility and rights for input files must be established separately. |
| [WinDurango](https://github.com/WinDurango/WinDurango/tree/ab7717f02119e375aa116acd3cf7676b1616b155) | Xbox One-to-Windows compatibility layer implementing console-specific interfaces and runtime behavior. | LGPL-3.0 repository metadata. Default-branch work observed 2026-11-26. | Candidate for owned software only after upstream coverage of boot, input and media is reproducible. |
| [XWine1](https://github.com/xwine1) | Developer describes Xbox One title translation for Windows. Some components are public. | No public full implementation and license were verified at review. Assess exposed component licenses independently. | Research only. No approved runnable package. |
| [xvalkyrie](https://github.com/sammwyy/xvalkyrie/tree/66e6cafaac631539e446f43a0d5c211bcd7c2aef) | Experimental host compatibility layer for Xbox One and Series executables, with Windows API/runtime shims. | GPL-3.0 repository metadata. Default-branch work observed 2026-11-29. | Research only. A Windows run with a legally built guest and a reproducible independent media/input loop is pending. |
| [xemu](https://github.com/xemu-project/xemu/tree/bac5e7d0f057938b50b5da32f7be29350f8c7f8e) and [Xenia](https://github.com/xenia-project/xenia/tree/95a5c3ee250f80c3b9d139658649d9ffb6db3eec) | xemu is QEMU-derived original Xbox hardware emulation. Xenia is primarily Xbox 360 emulation with CPU recompilation and graphics translation. | xemu has a GPL-2.0 core and other components under separate terms. Xenia uses BSD-3-Clause source terms. Latest checked revisions dated 2026-11-29 and 2026-02-18 respectively. [Xenia Canary](https://github.com/xenia-canary/xenia-canary/tree/1650ca70437245b312d24af5a1bd7d415e73297b) showed 2026-11 activity. | Legacy guest generations. Leave outside the One/Series adapter. |
| [mGBA](https://github.com/mgba-emu/mgba/tree/c4fe856f2b33d116b8f54267359d4c81653759f6), [Gambatte](https://github.com/libretro/gambatte-libretro/tree/b14881d382d251c75dcf465ccc9e0f1e1bb39ca9), [RetroArch](https://github.com/libretro/RetroArch/tree/v1.18.0) | Handheld CPU/PPU/APU emulation. mGBA covers GBA and GB/GBC, Gambatte covers GB/GBC. RetroArch hosts the distro cores in separate external processes. | MPL-2.0 for mGBA, GPL-2.0 for Gambatte, GPL-3.0 for RetroArch per upstream repositories. mGBA and Gambatte default-branch changes verified in 2026-11. The experiment uses versioned Ubuntu packages. | Legal owned ROM and software A/V/input experiment. Shipping or linking upstream binaries requires a separate packaging review. |

The [OpenOrbis project](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/tree/v0.5.4)
publishes a GPL-3.0 community toolchain with separately licensed components.
The [independent open shadPS4 tests](https://github.com/kaaburgh/shadps4-open-test/tree/eb1f2fefb1afc01baa2e2fa15265c81135b1c8e9)
document CPU/Vulkan and virtual-display results using their own guests. Review
their actual graphics/ABI claims per revision. AnyDualPlay's CPU fixture is
original and standalone. The project does not package any console-installable
binary, official SDK, firmware, keys, dumped game content or DRM helper.

## Physical acceptance protocol

1. Obtain vendor-authorized execution and explicit hardware authorization.
   Identify retail versus managed kit, firmware version, model, two owned
   signed packages, authorized profiles and platform-supported I/O.
2. Prove continuous progress of two independently installed titles with
   visible independent counters over an agreed interval. Track scheduling,
   resume/background behavior, shutdown and per-account save ownership. Log
   process evidence only through licensed interfaces and redact identifiers.
3. Observe real CPU/granted memory/GPU utilization under contention and each
   title's behavior under allocation pressure. Record thermal and power
   telemetry and whether device/encoder quotas are enforceable. Stop under
   the platform's operating limits.
4. Bind two physical controllers to different authorized users. Verify
   independent input, HDMI/capture or platform-supported output, per-title
   audio, two simultaneous encodes where permitted, audio/video sync,
   end-to-end latency, revocation, and survival of the peer title.
5. Require all resulting evidence and published interface support to accept
   native hosting. A documented platform restriction on any essential
   operation keeps the native route unavailable. Separate hardware tests
   are still required for Phase 1–5 release and feature gates.
