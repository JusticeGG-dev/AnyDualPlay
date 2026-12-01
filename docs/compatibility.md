# Compatibility and evidence matrix

Updated 2026-11-29. Research / pre-alpha. **A bounded Ubuntu headless host experiment
has runtime evidence; no end-to-end host/client product combination is supported.**
Design previews, source-backed research, model tests and actual host observations
are distinct evidence classes. “Designed” or “passed in CI” does not mean a physical
platform, decoder, store package or remote-play product has been validated.

| Track | Evidence available | Current claim and missing gate |
| --- | --- | --- |
| Ubuntu Linux host, X11 headless | Owned applications on separate Xvfb instances; [report and scope](../experiments/mission-001-linux-poc.md), [raw records](../experiments/evidence/mission-001/result.json) | Verified narrow synthetic input/framebuffer and local lifecycle subset. No physical display/controller, game, GPU/audio, encoder or remote client claim. |
| Ubuntu 24.04 host, systemd/cgroup v2 | Distinct users, quota readback, controlled CPU contention, aggregate OOM, group teardown and supervisor restart; [report](../experiments/mission-002-linux-host.md), [raw records](../experiments/evidence/mission-002/result.json) | Verified one disposable x86_64 CI configuration: kernel 7.0.0-1020-azure, Python 3.12.3, systemd 255.4-1ubuntu8.19. Root and owned workloads trusted; no hostile-code or production isolation claim. |
| Linux three- and four-session lab | [Phase 5 report](phase-5/report.md) and [versioned game observations](phase-5/games.json) | Loopback MJPEG/PCM, live cgroup profile changes and a separate software H.264/AAC benchmark observed. Physical playback, GPU enforcement and production game compatibility remain pending. |
| Ubuntu 24.04 consolidation lab | [Phase 7A procedure](phase-7a/linux-lab.md) | User-prefix host and Qt client; owned software workloads and bounded private loopback routes. Physical qualifications are recorded separately in the release gate. |
| Integrated Linux H.264/AAC lab | [Phase 7C controlled result](phase-7c/report.md) | Software 1280×720 under motion through the Qt SDK on loopback and authenticated SSH between software namespaces. The reported first decode and delivery cadence do not measure display photons, physical audio, GPU acceleration or hardware/network compatibility. |
| Debian host | No runtime validation; the owner mentioned an important private server reachable by SSH | Unproven. It was not connected to or used for the recorded stress tests. SSH access alone does not validate physical display/controller routes. |
| PS5 host with two independent workloads | [Official-source desk research](../research/ps5-feasibility.md) and [M002 report](phase-1/m002-ps5.md); no runtime result | NO-GO for implementation through the reviewed public interfaces. This is not proof about undocumented hardware capabilities or a tested console. Single-session Remote Play is a different scope. |
| Windows host | Planning directory only | Unproven; requires a separate host primitive, rights/dependency review and measured evidence. |
| macOS host | Planning directory and local development/check execution only | Unproven as an independent-session host. Passing local model/documentation tests does not establish hosting. |
| SteamOS host | Planning directory only | Unproven; generic Ubuntu evidence cannot establish SteamOS support. |
| PS4 / Xbox native hosts | [Phase 6 platform decisions](../research/phase-6-console-feasibility.md#platform-decisions) | Native two-title scheduling and independent routes are blocked. The maintained prototype admits only allowlisted desktop workloads. |
| Desktop emulation and hybrid placement | [Phase 6 scope and report](phase-6/report.md) | Stand-alone shadPS4 CPU experiment and bounded Linux Game Boy sessions. Physical console and multi-machine validation remain open. |
| Desktop PC/Mac remote client | [Shared native client](../clients/shared/README.md) and [Phase 4 evidence](phase-4/report.md) | Real Linux loopback native replay. Windows and macOS build/UI smoke only. Physical devices and public connections remain pending. |
| Mobile phone/tablet remote client | Same local design prototype and conceptual flows; [track requirements](../clients/mobile/README.md) | Design-only. No iOS/Android runtime, secure-store behavior, gamepad or background/reconnect evidence. |
| TV app / TV-connected remote client | Same local design prototype and conceptual flows; [track requirements](../clients/tv/README.md) | Design-only. No TV platform package, remote/gamepad navigation on hardware, codec/store or credential-storage validation. |

## How to update a claim

Link the exact source revision, authorized environment, procedure, actual result,
raw sanitized observations, acceptance outcome and limitations. Retain negative
results. Name the tested host/client pairing and precise software/device versions;
leave unavailable metrics null instead of fabricating zeros. A real headless
runtime result may establish its narrow host property, while physical and remote
end-to-end claims still require their own evidence.

The [independence protocol](../experiments/linux-independent-sessions.md) and
[benchmark method](../benchmarks/README.md) define broader gates. Security properties
proposed in the [client contract](client-session-contract.md) need executed tests
against an approved implementation; a UI state change is not authentication,
revocation or replay-resistance evidence. Phase 2 remains subject to owner approval.
