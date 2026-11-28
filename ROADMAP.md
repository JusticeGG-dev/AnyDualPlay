# Roadmap

Status: research / pre-alpha. Milestones are evidence gates, not delivery dates.

The owner's six canonical [Phase1 missions](docs/phase-1/README.md) have their own
[per-criterion ledger](docs/phase-1/acceptance.json). Historical M0/M1/M2 below are
engineering milestones, not mission numbers. Phase1 remains incomplete at the
physical/media Linux gate; no Phase2 implementation is authorized.

## M0 — Research and governance foundation

- Establish project policies, minimal CI, issue templates, and scoped repository access.
- Recover and privately review the seven original PDFs, or record their absence.
- Define independent sessions, threat boundaries, and measurable success criteria.
- Review dependency, patent, codec, and redistribution constraints before adoption.

Exit: repository checks pass, evidence is traceable, missing sources are explicit.

## M1 — Linux independent-session experiment

- Compare display/session mechanisms using documented, lawful APIs.
- Demonstrate two independently controlled workloads on one Linux host.
- Establish authenticated per-session input/media routing and teardown.
- Measure contention, quota rejection, recovery, and admission under resource pressure.

Exit: publish reproducible hardware/software configuration and raw sanitized
measurements; show isolation and cleanup. A unit-tested model alone is insufficient.

Mission 001 implements and verifies the headless subset: see the
[executed report](experiments/mission-001-linux-poc.md). M1 remains open for
physical interactive validation and media routing.
[Mission 002](experiments/mission-002-linux-host.md) now verifies a bounded
systemd/cgroup-v2 host-enforcement and supervisor-restart subset on Ubuntu CI;
encoder/device capacity and broader contention remain unproven.

## M2 — Transport and client feasibility

- Prototype authenticated encrypted transport and reconnect/revocation semantics.
- Investigate PC/Mac desktop, mobile, and TV decoder/input constraints.
- Measure end-to-end latency, jitter, loss, A/V synchronization, and accessibility.

Exit: at least one measured Linux-host/client path, with a precise support matrix.

## Parallel R1 — PS5 feasibility

- Inventory publicly documented supported interfaces and their restrictions.
- Distinguish remote display from simultaneous independent sessions.
- Record negative results and legal/technical blockers without promising support.

Exit: evidence-backed go/no-go report. No circumvention or proprietary material.

## Later candidates

Windows, macOS, SteamOS, PS4, and Xbox require their own feasibility reports,
dependency review, hardware evidence, and maintenance ownership. Directory names
are planning scope, not a compatibility statement.
