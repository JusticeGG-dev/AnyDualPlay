# Core

`session_budget.py` is a small executable reference model for atomic admission
against CPU units, memory MiB, and encoder slots. CPU units are arbitrary policy
units, not measurements or host percentages. It rejects duplicate identities and
overcommit and provides idempotent release. No workload is launched.

Future core contracts must bind authenticated identity to workload, input,
media, resource ownership, lifecycle state, and revocation. The model provides
no OS enforcement, authorization, network protocol, persistence, or multi-process
coordination. Do not use it as a production resource manager.

`engine.py` now provides a backend protocol and local session orchestration,
`routes.py` bounded software-only routes, and `saves.py` atomic owner slots.
`release_gate.py` rejects unmet feature/v0.1 criteria. See the verified
[Phase 2 scope](../docs/phase-2/report.md). The Linux host adapter interprets CPU
units as percent of one CPU; this does not change the generic budget model into
a host capacity detector. The [Phase 3 lab](../docs/phase-3/report.md) reuses the
engine with a distinct trusted local X11 backend, not a production isolation claim.
