# AnyDualPlay documentation index

Reconstructed on 2026-11-28 from the current owner brief and available repository
sources. Research / pre-alpha. This is a newly authored navigation and project
brief, not a recovered original document. See [M005](m005-documentation.md) and the
[source register](../../research/source-register.md) for provenance and limits.

## Canonical phase-1 mission map

The current owner brief defines the following six missions. Their identifiers
must not be confused with roadmap milestones or historical experiment numbers.
A row identifies scope and evidence routes, not a completion declaration; the
phase-1 coordinator verifies each mission's own criteria and records its status.

| Canonical mission | Purpose and available routes | Completion boundary |
| --- | --- | --- |
| M001 — Linux Proof of Concept | [Headless session experiment](../../experiments/mission-001-linux-poc.md), [host-enforcement/recovery experiment](../../experiments/mission-002-linux-host.md), [raw X11 evidence](../../experiments/evidence/mission-001/result.json), [raw host evidence](../../experiments/evidence/mission-002/result.json) | Headless Linux results exist; physical independent control/media and broader host requirements remain separate gates |
| M002 — PlayStation 5 research | [PS5 mission report](m002-ps5.md), [source-backed feasibility track](../../research/ps5-feasibility.md), [issue #12](https://github.com/JusticeGG-dev/AnyDualPlay/issues/12) | Public-interface go/no-go research can conclude independently; no unperformed PS5 hardware validation may be claimed |
| M003 — Visual identity and branding | [Brand mission/acceptance record](m003-branding.md), [brand asset inventory](../../design/brand/README.md); [third-party notices](../../THIRD_PARTY_NOTICES.md) govern asset provenance | Design delivery/visual review must be distinguished from legal trademark clearance or owner adoption |
| M004 — Discord community organization | [Community organization and acceptance record](m004-discord.md); [governance](../../GOVERNANCE.md) and [conduct rules](../../CODE_OF_CONDUCT.md) provide the existing foundation | A written organization plan is distinct from verified live configuration; target-server authority and sensitive changes must be resolved before execution |
| M005 — Documentation recovery or reconstruction | [Mission report](m005-documentation.md), this index and [source register](../../research/source-register.md) | Reconstruction can be delivered honestly while original seven-PDF recovery remains blocked in [issue #1](https://github.com/JusticeGG-dev/AnyDualPlay/issues/1) |
| M006 — Remote application design | [Remote-app mission/acceptance record](m006-remote-apps.md), [local design prototype](../../design/prototype/README.md), [proposed client session contract](../client-session-contract.md), [desktop requirements](../../clients/desktop/README.md), [mobile requirements](../../clients/mobile/README.md), [TV requirements](../../clients/tv/README.md), [architecture](../architecture.md), [client issues #10](https://github.com/JusticeGG-dev/AnyDualPlay/issues/10) and [#11](https://github.com/JusticeGG-dev/AnyDualPlay/issues/11) | Design flows, states and accessibility can be reviewed without claiming an implemented or measured remote client |

Historical `experiments/mission-002-linux-host.md` and PR #16 describe additional
Linux host-enforcement work. They are **M001 technical evidence** in this phase-1
map, not PlayStation research. Existing `ROADMAP.md` milestone M1/M2 labels likewise
represent technical evidence gates, not these six mission identifiers. Preserve
those historical names when citing existing run/commit evidence.

## Start with scope and truth boundaries

- [README](../../README.md): project purpose, implementation overview and validation entry point.
- [Roadmap](../../ROADMAP.md): technical gates, prioritization and remaining evidence.
- [Architecture](../architecture.md): implemented host subset, proposed remote system, independence and trust boundaries.
- [Proposed client/session contract](../client-session-contract.md): identities, authorization, pairing, reconnect, bounded queues and transport candidates; design-only.
- [Compatibility matrix](../compatibility.md): distinguish tested scope from unsupported combinations.
- [Linux-first decision](../decisions/0001-linux-first.md) and [headless primitive decision](../decisions/0002-linux-headless-poc.md): rationale and explicit limits.
- [Research provenance](../../research/README.md), [source register](../../research/source-register.md) and [privacy gate](../../research/privacy-review.md): how sources become publishable evidence.

A dated setup report is historical evidence for its own checks. A new measured
experiment may establish a narrow capability without establishing production
support. Prefer the exact report, source revision, run and raw record for a claim;
never silently generalize one configuration to another operating system/device.

## Source, execution and measured evidence

| Task | Entry point | What it establishes |
| --- | --- | --- |
| Understand admission units and behavior | `core/session_budget.py`, `tests/test_session_budget.py` | Thread-safe reference bookkeeping; not OS isolation |
| Run the foundational suite | `python3 -m unittest discover -s tests -v` | Tests enabled by the current environment; skipped integration tests are not passes |
| Check repository structure and links | `python3 tests/check_repository.py` | Required foundation files and local Markdown link destinations |
| Reproduce owned X11 sessions | [Linux PoC commands and report](../../experiments/mission-001-linux-poc.md), `platforms/linux/poc/`, `tests/test_linux_poc.py` | Headless input/framebuffer routing, failure cleanup and per-process checks |
| Reproduce aggregate limits/recovery | [Disposable-host commands and report](../../experiments/mission-002-linux-host.md), `platforms/linux/host/`, `tests/test_linux_host.py` | Explicitly authorized root/systemd/cgroup-v2 experiment; not an ordinary PR test or shared-server task |
| Inspect stable observations | [X11 trial JSON](../../experiments/evidence/mission-001/result.json), [host trial/resource JSON](../../experiments/evidence/mission-002/result.json) | Sanitized observations for their exact documented source/runtime |
| Design a full hardware experiment | [Independent-session protocol](../../experiments/linux-independent-sessions.md), [benchmark methodology](../../benchmarks/README.md) | A protocol and future measurement requirements, not completed hardware evidence |

The local macOS suite explicitly omits Linux/systemd execution unless opted in on
an appropriate authorized host. A Debian machine reachable by SSH is not physical
screen/controller evidence; the important private Debian server mentioned by the
owner was not used for the recorded stress tests. Do not copy those stress commands
to a shared or important server without a new environment-specific decision.

## Project policies and maintenance

- [AGENTS](../../AGENTS.md), [contribution workflow](../../CONTRIBUTING.md) and [PR template](../../.github/PULL_REQUEST_TEMPLATE.md).
- [Security requirements and reporting](../../SECURITY.md).
- [Dependency review](../dependencies.md), [third-party notices](../../THIRD_PARTY_NOTICES.md), [Apache-2.0 license](../../LICENSE) and [project notice](../../NOTICE).
- [Governance](../../GOVERNANCE.md) and [code of conduct](../../CODE_OF_CONDUCT.md).
- [Repository administration policy](../repository-administration.md) and [dated setup verification](../setup-status.md); live permissions must be rechecked before consequential changes.
- [Issue backlog](https://github.com/JusticeGG-dev/AnyDualPlay/issues), [M001 PR #15](https://github.com/JusticeGG-dev/AnyDualPlay/pull/15) and [Linux enforcement PR #16](https://github.com/JusticeGG-dev/AnyDualPlay/pull/16); a proposed or tested branch is not necessarily merged into `main`.

## Evidence gaps that the reconstruction preserves

The original seven PDFs have unknown filenames, authorship, content, rights and
hashes. They have not been recovered or reviewed, and this index supplies none of
those missing facts. It also does not convert diagrams, brand assets, community
plans or client wireframes into tested product behavior. A phase-1 final report
must identify each delivered artifact, actual check, acceptance outcome and blocker.
Phase 2 remains closed until the owner approves starting it.
