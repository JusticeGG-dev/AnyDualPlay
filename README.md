![AnyDualPlay research identity](design/brand/logo-light.svg)

# AnyDualPlay

**Research / pre-alpha. No working remote-play product or platform compatibility is claimed.**

AnyDualPlay investigates independent interactive sessions from a host to TV, PC,
Mac, and mobile clients. Linux is the first implementation target. PS5 feasibility
research proceeds in parallel; PS4 and Xbox are research candidates only.

Independent sessions mean separate workloads, identities, input routes, media
streams, and resource budgets. Mirroring one console output to several screens
is not evidence of independent sessions. A console may not support the proposed
model at all. Any unsupported path must be documented as such.

## Current evidence

- Two owned Linux X11 test workloads run on distinct virtual displays with
  independently routed synthetic input and framebuffer output. The
  [headless PoC report](experiments/mission-001-linux-poc.md) records the exact
  experiment and limitations; this is real headless rendering, not physical
  screen/controller or end-to-end remote-play validation.
- A separate [Ubuntu systemd/cgroup-v2 experiment](experiments/mission-002-linux-host.md)
  verifies distinct users, aggregate quotas, controlled contention/OOM, teardown
  and supervisor-restart cleanup. Root and the owned test workloads are trusted;
  it establishes neither a hostile-code boundary nor Debian/production support.
- `core/session_budget.py` remains a thread-safe in-memory reference model.
  Reservation bookkeeping and its unit tests are distinct from OS enforcement.
- [PS5 public-interface research](research/ps5-feasibility.md) concludes a scoped
  NO-GO for implementing two independent workloads through the reviewed public
  interfaces. No PS5 hardware integration or runtime result is claimed.
- Phase-1 brand assets and [remote-app design previews](design/prototype/README.md)
  are design artifacts. The [client identity/session contract](docs/client-session-contract.md)
  remains a proposed production contract. The [Phase 3 lab](docs/phase-3/report.md)
  adds actual loopback TLS pairing, software video/audio and a headless client;
  it does not establish Internet or physical audiovisual gameplay support.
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
- [Roadmap](ROADMAP.md) and [actionable work](https://github.com/JusticeGG-dev/AnyDualPlay/issues)
- [Architecture](docs/architecture.md), [platform evidence matrix](docs/compatibility.md)
- [Proposed client session contract](docs/client-session-contract.md) and [design preview](design/prototype/README.md)
- [Linux experiment plan](experiments/linux-independent-sessions.md)
- [PS5 research boundaries](research/ps5-feasibility.md)
- [Research provenance and privacy gate](research/README.md)
- [Contributing](CONTRIBUTING.md), [security](SECURITY.md), [governance](GOVERNANCE.md)

## Validate the foundation

With Python 3.11 or newer, from the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 tests/check_repository.py
```

The reference model uses Python's standard library. Linux graphical/host
experiments use the external test packages and explicit environment prerequisites
listed in their reports; skipped integration tests are not execution evidence.
See [third-party notices](THIRD_PARTY_NOTICES.md) before adding dependencies.

## Repository layout

| Path | Purpose |
| --- | --- |
| `core/` | Session contracts and resource admission reference model |
| `platforms/{linux,windows,macos,steamos,ps4,ps5,xbox}/` | Platform research and future adapters |
| `clients/{desktop,mobile,tv}/` | Client requirements; no implemented remote clients |
| `design/` | Original brand assets and local app-design prototype; no remote connection |
| `research/` | Sources, evidence boundaries, privacy review |
| `experiments/` | Reproducible protocols; no fabricated results |
| `benchmarks/` | Measurement methodology and future evidence |
| `tests/` | Reference-model tests and repository checks |
| `docs/` | Architecture, decisions, operations, dependency policy |
| `.github/` | CI and contribution templates |

## License

Original code and original project documentation are licensed under
[Apache License 2.0](LICENSE). Third-party code, documents, assets, codecs,
protocol implementations, and trademarks retain their respective rights.
Every future dependency requires compatibility and provenance review before
inclusion. This license grants no rights to proprietary console firmware,
SDKs, keys, or restricted materials.

## Mission 001 Linux headless prototype

The [reproducible PoC](experiments/mission-001-linux-poc.md) implements two owned
X11 workloads with distinct input/framebuffer routes, lifecycle cleanup and
resource admission. The [decision and boundaries](docs/decisions/0002-linux-headless-poc.md)
separate actual Xvfb graphics tests from physical hardware validation. This does
not establish production compatibility or complete the M1 roadmap gate.

## Historical Mission 002 host-enforcement experiment

The [executed host experiment](experiments/mission-002-linux-host.md) adds separate
systemd dynamic users, aggregate CPU/memory/task limits and supervisor-restart
revocation on an authorized disposable Ubuntu host. Its controlled CI evidence
is headless; physical Linux devices and production support remain unverified.
Both Linux experiment reports support canonical phase-1 M001; canonical M002 is
PS5 research. See the phase-1 documentation map for the full six-mission scope.
