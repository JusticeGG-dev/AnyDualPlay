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

- Repository scaffolding, English project policies, and CI are provided.
- `core/session_budget.py` is an in-memory resource admission reference model.
  Its unit tests do not establish OS isolation, streaming, gaming, or hardware support.
- No capture, encoder, network transport, controller routing, authentication,
  desktop/mobile/TV client, or platform integration is implemented.
- No hardware benchmark or multi-user gameplay validation has been recorded.
- The seven original research PDFs have not been recovered. No reconstruction
  or substitute is presented as an original document.

## Start here

- [Verified repository setup](docs/setup-status.md)
- [Roadmap](ROADMAP.md) and [actionable work](https://github.com/JusticeGG-dev/AnyDualPlay/issues)
- [Architecture](docs/architecture.md), [platform evidence matrix](docs/compatibility.md)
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

There are no runtime dependencies beyond the Python standard library for this
reference model. See [third-party notices](THIRD_PARTY_NOTICES.md) before adding dependencies.

## Repository layout

| Path | Purpose |
| --- | --- |
| `core/` | Session contracts and resource admission reference model |
| `platforms/{linux,windows,macos,steamos,ps4,ps5,xbox}/` | Platform research and future adapters |
| `clients/{desktop,mobile,tv}/` | Client requirements; no implemented clients |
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

## Mission 002 host-enforcement experiment

The [executed host experiment](experiments/mission-002-linux-host.md) adds separate
systemd dynamic users, aggregate CPU/memory/task limits and supervisor-restart
revocation on an authorized disposable Ubuntu host. Its controlled CI evidence
is headless; physical Linux devices and production support remain unverified.
