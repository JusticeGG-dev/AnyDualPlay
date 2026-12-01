<picture>
  <source media="(prefers-color-scheme: dark)" srcset="design/brand/logo-dark.svg">
  <img src="design/brand/logo-light.svg" alt="AnyDualPlay">
</picture>

# AnyDualPlay

**Research into independent remote-play sessions, starting with Linux.**

An Apache-2.0 open-source research project from JusticeGG-dev.

**Status · Research / pre-alpha.** GitHub hosts the source and experimental
evidence. There is no supported release. Native console hosting remains
unavailable through the reviewed public interfaces.

[How it works](#how-it-works) · [Technical evidence](#technical-evidence) ·
[Contribution paths](community/contributor-paths.md) · [Roadmap](ROADMAP.md)

## The vision

Run distinct interactive workloads on one host. Each session has its own
identity, input route, picture, audio, and resource budget. The Linux work
starts with owned, reproducible workloads. The next validation target is
independent use on real devices with measured resource enforcement.

## How it works

The installable research lab on `main` includes a Linux loopback host and a
native Qt client with desktop and TV layouts. It exercises paired software
video and audio, session-bound input, reconnect, targeted revocation and cleanup.
[Install the Linux lab](docs/phase-7a/linux-lab.md)

The lab starts two controlled workloads and keeps their input and media paths
separate. This diagram shows the logical routes in the Linux loopback lab.

```mermaid
flowchart LR
    subgraph HOST["Linux host · private loopback lab"]
        direction LR
        A["Owned workload A"] --- AS["Session A · X11 + audio sink"]
        B["Owned workload B"] --- BS["Session B · X11 + audio sink"]
        AS <-->|"Session A grant"| TLS["Paired TLS transport"]
        BS <-->|"Session B grant"| TLS
    end
    TLS <-->|"A · input / video / audio"| CA["Lab client A"]
    TLS <-->|"B · input / video / audio"| CB["Lab client B"]
```

Each client sends input under its own grant and receives that session's media.
The lab has observed separate virtual routes and targeted revocation. Physical
controller assignment, playback, and network operation require separate tests.

## Technical evidence

| Area | Research evidence integrated in `main` |
| --- | --- |
| Linux session routes | Two owned X11 workloads with independent virtual displays, synthetic input, framebuffer observation, and cleanup. [X11 proof of concept](experiments/mission-001-linux-poc.md) |
| Linux resource enforcement | Distinct users, CPU and memory controls, contention and restart recovery on a disposable Ubuntu runner using systemd/cgroup v2. This was a separate experiment with trusted workloads. [Host experiment](experiments/mission-002-linux-host.md) |
| Streaming and clients | TLS pairing, software MJPEG/PCM, and session-bound input over loopback. The Qt SDK and desktop/TV-layout client exercised Linux loopback; Windows and macOS have native CI builds and offscreen smoke evidence. [Streaming lab](docs/phase-3/report.md) · [Shared client](docs/phase-4/report.md) |
| Phase 7A software soak | Two concurrent 640×400 sessions sustained 24.77–24.89 median receive FPS over about 120 seconds on one disposable Ubuntu runner. Each decoded 3,000 frames and received 1,000 PCM chunks. The run exercised recovery and targeted revocation. These are software loopback measurements. [Phase 7A report](docs/phase-7a/report.md) · [Retained evidence](experiments/evidence/phase-7a/README.md) |
| Multiple sessions | Three- and four-session Linux trials, plus a separate software H.264/AAC codec experiment. [Multiplay report](docs/phase-5/report.md) |
| Emulation and placement | Owned Game Boy workloads streamed in Linux loopback. An owned desktop PS4 emulator guest exercised a CPU callback. The placement trial used multiple host processes on one runner. [Emulation and hybrid evidence](docs/phase-6/report.md) |

### Phase 7B integrated Linux host

[Phase 7B](docs/phase-7b/report.md) adds an operator-run Linux lab host on
`main`. Separate systemd workers ran the X11 probe over IPv4 loopback with
distinct non-root UIDs and observed cgroup limits of 65% of one CPU core and
640 MiB of memory per service. The final-head Ubuntu runs used 320×200
software MJPEG/PCM over TLS.

| Concurrent services | Duration per session | Frames / PCM chunks per session | Median receive FPS |
| --- | ---: | ---: | ---: |
| 2 | 120.29 s | 2,160 / 720 | 18.00 |
| 4 | 121.15–121.47 s | 2,310 / 770 | 19.32–19.44 |

The runs exercised targeted revocation, peer continuity, cleanup, and
owner-scoped native Freeciv server-state restore after a graphics failure.
The stream carried the X11 test probe. A separate local 720p H.264/AAC
capture and a Debian software dependency qualification had their own
test setups. Physical private routes, GPU enforcement and v0.1 acceptance
remain open. [Final-head runtime CI](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46354942938)
· [Integration PR](https://github.com/JusticeGG-dev/AnyDualPlay/pull/64)

### What remains open

- The v0.1 gate requires physical interactive routes, GPU enforcement, physical
  controller ownership, physical audio and synchronization, end-to-end video
  measurements, and in-game save integration. [Release criteria](docs/phase-2/gates.json)
- Steam Deck, SteamOS, mobile and TV-device testing remain open. Public Internet
  service exposure and physical host/client operation are outside the demonstrated
  evidence. The default branch targets research use with authorized equipment.
  [Platform evidence matrix](docs/compatibility.md)
- Public-interface research leaves native PS4, PS5 and Xbox multi-title hosting
  blocked. Desktop emulation and private placement have their own evidence.
  [Console feasibility](research/phase-6-console-feasibility.md)

### Research and milestone records

- The seven original research PDFs remain unavailable. The
  [documentation reconstruction](docs/phase-1/m005-documentation.md) is newly
  authored from available sources and is never presented as recovered research.
  The owner authorized Phase 2 M007–M016; see the [implementation report](docs/phase-2/report.md).
  M001 remains partial, and physical/media evidence gates corresponding features and v0.1.
  The owner authorized [Phase 4 M024–M032](docs/phase-4/authorization.json).
  One [shared native SDK and desktop/TV app](clients/shared/README.md) is implemented;
  platform acceptance remains partial. The owner authorized
  [Phase 5 M033–M038](docs/phase-5/authorization.json). The bounded multiplay
  measurements and remaining gates are in the [Phase 5 report](docs/phase-5/report.md).
  [Phase 6](docs/phase-6/report.md) records the native console blockers and
  the bounded desktop emulator and private hybrid placement experiments.
- [Phase 7A](docs/phase-7a/report.md) audits acceptance and
  [documents the installable Linux lab](docs/phase-7a/linux-lab.md).

## Start here

- [Phase-1 documentation and six-mission map](docs/phase-1/documentation-index.md)
- [Verified repository setup](docs/setup-status.md) (dated administration snapshot)
- [Architecture](docs/architecture.md) and [Linux experiment protocol](experiments/linux-independent-sessions.md)
- [Contributing](CONTRIBUTING.md), [security](SECURITY.md), [governance](GOVERNANCE.md), and [code of conduct](CODE_OF_CONDUCT.md)

## Contribution paths

**Priority: volunteers with physical Linux hardware.** A Linux desktop, laptop,
or mini PC with AMD, NVIDIA or Intel graphics can help with setup and GPU inventory. Access to two client devices,
controllers and audio outputs helps plan the later private multi-device tests.
Steam Deck owners can help define a SteamOS test matrix.

Share your setup and one test you could help run in
[GitHub Discussions](https://github.com/JusticeGG-dev/AnyDualPlay/discussions/65).
Start with the [hardware collaborator protocol](docs/phase-7a/hardware-protocol.md).
Use equipment you already have.

| Difficulty | Typical first contribution |
| --- | --- |
| Starter | Review the evidence and instructions, record a documented blocker, or prepare a test matrix. |
| Intermediate | Reproduce the Linux lab or design a measurable Steam Deck, media, or emulation test. |
| Advanced | Review GPU enforcement, device ownership, transport and dependencies, or authorized console feasibility. |

The [specialty guide](community/contributor-paths.md) maps each path to an
existing issue or source, including separate AMD, NVIDIA and Intel approaches.
Use the contribution guide and agree an exact test scope before hardware work.
Use [private vulnerability reporting](SECURITY.md) for security findings.

## Validate the foundation

With Python 3.11 or newer, from the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 tests/check_repository.py
```

The integration experiments have additional prerequisites in their reports.
Record skips when sharing a result.

| Path | What it contains |
| --- | --- |
| `core/`, `platforms/`, `streaming/` | Session contracts, host adapters and lab media transport |
| `clients/`, `design/` | Shared Qt client and SDK, client research and visual identity |
| `docs/`, `research/`, `experiments/`, `benchmarks/` | Decisions, evidence and measurement methods |
| `community/` | Contributor paths, community records and website review source |

Original code and documentation use [Apache License 2.0](LICENSE).
See [third-party notices](THIRD_PARTY_NOTICES.md) and the
[dependency policy](docs/dependencies.md) for provenance and license review.
