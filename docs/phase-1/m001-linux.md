# Phase 1 M001 — Linux Proof of Concept

Date: 2026-11-28. Status: **verified headless subset; full experiment incomplete**.
Related: #5, #6, #7, #8 and PRs #15/#16. This record consolidates existing evidence;
it does not claim a new hardware test or repeat destructive pressure on a private host.

## Preserved evidence

The historical [Mission 001 X11 experiment](../../experiments/mission-001-linux-poc.md)
and [Mission 002 host-enforcement experiment](../../experiments/mission-002-linux-host.md)
both belong to canonical Phase 1 M001. Their original paths/commit/run references
are retained. Canonical Phase 1 M002 now means PS5 research, as specified by the owner.

The original Ubuntu X11 run executed 14 tests without skips at source e275b84.
The later controlled systemd/cgroup-v2 run executed 19 tests without skips at e9def7b.
Actual graphical X11 clients and kernel controls ran on disposable Ubuntu CI;
these are not simulated model results, but they are headless, single-configuration
observations, not physical-device or end-to-end remote streaming validation.

| Criterion | Evidence | Current result |
| --- | --- | --- |
| Two owned graphical workloads with distinct input/framebuffer routes | Twenty trials per run, session counters and framebuffer hashes | Passed headless |
| Local authorization separation | Distinct X cookies, then distinct DynamicUser identities; cross-user read/signal denial | Passed in stated local scope |
| Resource admission and aggregate enforcement | CPU quota/throttling, memory hard-limit OOM, swap/task configuration, duplicate rejection | Passed bounded CPU/memory experiment |
| Lifecycle and recovery | Startup rollback, peer survival, cgroup/setsid-child removal, supervisor SIGKILL and same-token reconciliation | Passed bounded experiment |
| Actual physical display/controller ownership and interactive observation | No authorized interactive Linux machine/device pair is available | Blocked |
| GPU/encoder/audio/media path, end-to-end client, broader contention and latency targets | Not implemented/benchmarked | Pending separate prerequisite gates |

## Boundaries and access

The owner currently has macOS and an important private Debian server accessible
by SSH in principle. No endpoint/credentials were supplied and no SSH connection
or server modification was made. SSH access alone would not prove two physical
input/output routes. Keep workload exhaustion and service-failure tests on the
already authorized disposable CI environment; do not infer permission to deploy
or stress an important production server from general research authorization.

The root systemd controller is a local trusted experiment tool, not a hostile-code
sandbox or remote API. No public network service, encoder support, Debian support,
physical client support or console capability follows from these results.

## Acceptance decision

Do not mark canonical M001 complete by weakening the full experiment's acceptance
criteria. The existing headless/host-enforcement work is accepted evidence for its
subset. Physical/media and broader measurement criteria remain open. Continue
independent phase-1 research/design/community work while this gate is blocked.
A later authorized interactive Linux test needs an explicit device inventory,
reproducible protocol, measured separation and sanitized real observations.
No Phase 2 work is authorized by this record.

## M001-B follow-up

The [executable observer, VM assessment and collaborator protocol](../../experiments/mission-001-b.md)
add nested-display support, lifecycle fixes and a fresh 38-test controlled Linux
run. Local Mac guest startup remains blocked by memory pressure. No physical
ownership, remote-media or Phase 1 completion claim is added.
