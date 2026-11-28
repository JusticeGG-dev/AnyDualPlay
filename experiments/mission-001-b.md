# M001-B — executable validation and integration readiness

2026-11-28. Research / pre-alpha. Issue #23, PR #24. **M001 remains partial and
Phase 1 remains incomplete. Phase 2 is not authorized.** No private Debian host,
console, hardware change, purchase, VM installation or guest startup was used.

## Functional result and evidence

The executable `platforms.linux.poc.validate` compiles our own X11 probe, runs two
sessions with separate X authority, exercises 10 inputs per session, compares
framebuffers and peer counters, revokes one session and checks peer survival,
then reaps children and checks reservations. It saves four owned-frame PNGs and
sanitized JSON; it refuses to overwrite a result directory. It has no network
listener, media transport, audio, encoder or remote-client implementation.

The optional Xephyr backend nests each session in an authorized parent X display.
Parent authorization is used only by the nested server; children retain their
own session authority. Manual mode prompts for one Space per trial. Keyboard
focus routing is not exclusive ownership of two keyboards/controllers.

[Controlled CI run 46178944755](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46178944755)
at source `215237d24ec79b409d89e3caf15f7dfd2ea8aa75` passed all three jobs:

- Foundation: 38 discovered, 29 passed, 9 intentionally skipped; 13 design scenarios passed.
- Linux: 38 discovered, 34 passed, 4 privileged-host tests skipped. Both Xvfb and
  Xephyr-on-Xvfb actually ran. This is real Linux/X11 execution, entirely headless.
- Explicit disposable root/systemd job: **38 passed, zero skips**, including
  aggregate OOM, CPU throttling, cross-user denial, supervisor restart, routing
  and cleanup. This does not establish a hostile-code security boundary.

Durable [raw evidence](evidence/mission-001-b/routes.json) records 20 trials,
unchanged peers, peer survival, all children reaped and empty reservations.
[Host evidence](evidence/mission-001-b/host.json) records OOM at 256 MiB, peer
survival and recovery; the soft memory high was raised to the hard maximum only
for that deliberate OOM test. Selected distro versions and SHA256SUMS are beside
these records. Full package lists remain in the CI artifacts (14-day retention).
Owned PNGs contain only our test graphics; no desktop or private screen was captured.

Local probe timings were median 13.83 ms, p95 13.89 ms, p99 25.98 ms. These include
helper startup, polling and capture; they are **not** glass-to-glass or remote
latency. Ten samples per direction are exploratory, not a performance guarantee.
Each synthetic event wait and subsequent pixel wait has its own 2-second bound;
manual input allows 30 seconds, followed by a 2-second pixel wait. These are
experiment failure bounds, not product latency targets. Audio, encoder capacity
and glass-to-glass measurements remain null.

## Pending criteria: what a VM can establish

This extends the [canonical M001 acceptance record](../docs/phase-1/m001-linux.md)
without removing or weakening its physical/media gates.

| Criterion | VM / CI capability | Remaining evidence |
| --- | --- | --- |
| Two graphical applications and input/framebuffer separation | Real X11 clients run headless; nested GUI can be observed inside a graphical Linux VM | Headless passed; visible human observation has not run |
| Authorization, process identities, admission and lifecycle | Linux VM with working systemd/cgroup v2 can test these kernel facilities | Passed on disposable Ubuntu CI; Mac guest not tested |
| CPU/memory contention, rollback and recovery | Reproducible in a disposable VM; results describe its allocated virtual resources | Passed CI; not host-wide or hardware performance proof |
| Actual independent display/controller routes | VM focus can test window routing, not two exclusive device owners | Actual device inventory and independently assigned routes still blocked |
| Physical HID hotplug, disconnection and exclusive ownership | Requires real devices and an authorized device-assignment implementation; verified passthrough could be a test configuration | Neither adapter nor device evidence exists; Orb isolated mode has no USB passthrough |
| GPU hardware encoder and physical scanout claims | Require the actual GPU/driver/display path, on Linux hardware or demonstrably working passthrough | Software frames/virtual display cannot establish these claims |
| Audio, synchronization, capture/encode/decode and remote end-to-end behavior | Functional software paths can be developed/tested in a VM; none are implemented by this observer | Remain pending; physical audio/display measurements require actual endpoints |
| Broader contention and latency targets | VM can measure its local software path; real network/device claims require those paths and a defined workload/target | No new product thresholds or end-to-end claims are introduced |

Visible GUI testing does **not inherently require bare metal**: a VM with a Linux
X desktop can host the nested windows. Physical device claims do require actual
devices. No graphical guest was displayed or manually observed in this mission.

## Mac feasibility and stop conditions

The existing OrbStack CLI supports per-machine limits and isolated machines.
[Official isolation documentation](https://docs.orbstack.dev/machines/isolated)
describes removal of host mounts, SSH-agent forwarding and device integration;
`--isolate-network` also blocks other machines/host IPs while retaining internet.
OrbStack machines share one Linux kernel, so this is not a separate-kernel VM
boundary. [Machine documentation](https://docs.orbstack.dev/machines/) covers
resource limits and services; it does not provide GUI apps by default.

A separate-kernel graphical alternative is the free upstream download of
[UTM](https://getutm.app/), using a guest matching the Mac CPU architecture.
Disable [directory and clipboard sharing](https://docs.getutm.app/settings-qemu/sharing/),
USB redirection and bridged networking; review network isolation before starting.
This is a researched alternative, not an installed or validated configuration.
No paid App Store purchase or new virtualization software was necessary for the
current headless work. Installing another VM would not remove present host pressure.

The read-only preflight `tools/m001b_vm_preflight.py` observed 16 GiB RAM,
about 30 GiB free storage and memory-pressure dispatch flag **2 (warning)**.
See [retained assessment](evidence/mission-001-b/mac-preflight.json). It therefore
returned exit 3 and **no guest was created**. The sysctl exports dispatch flags
(normal 1, warning 2, critical 4), not the internal XNU pressure enum. Source:
[Apple sysctl implementation](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_memorystatus_notify.c).

Future bounded trial, only after a fresh preflight succeeds:

```sh
python3 tools/m001b_vm_preflight.py --output work/mac-preflight-new.json
# Continue only with exit 0, normal pressure and no important active host workload.
orbctl list
# Abort if this name already exists; do not reuse an unknown guest.
orbctl create --isolated --isolate-network --memory 1536M --cpus 1 --disk 3G --user adp ubuntu:24.04 anydualplay-m001b
# Stop only the guest created for this experiment when finished or pressure rises:
orbctl stop anydualplay-m001b
```

The proposed 1 CPU / 1536 MiB / 3 GiB guest is a headless feasibility budget, not
proof that all packages fit or that host usage is bounded by guest memory alone.
Use at most one guest and one test run at a time. Stop the named guest on memory
warning/critical, responsiveness impact, disk exhaustion or unexpected integration.
Do not raise global OrbStack limits, stop the whole service, close user apps or
mount host folders to make the test pass. A full graphical guest needs a separate
resource assessment; the small headless budget is not a desktop specification.

## Reproducible collaborator protocol

Use a clean, disposable, authorized Ubuntu 24.04 Linux host/VM. Do not use a
production or important private server. Native Linux X desktop is needed only
for the optional visible step; headless routes and host controls need no monitor.

```sh
sudo apt-get update
sudo apt-get install --no-install-recommends -y python3 build-essential xvfb xauth xserver-xephyr libx11-dev libxtst-dev
# In a new clone; pin the reviewed commit rather than an unreviewed moving branch:
git clone https://github.com/JusticeGG-dev/AnyDualPlay.git AnyDualPlay-m001b
cd AnyDualPlay-m001b
git checkout --detach 215237d24ec79b409d89e3caf15f7dfd2ea8aa75
python3 -m unittest discover -s tests -v
ANYDUALPLAY_LINUX_POC=1 python3 -m unittest discover -s tests -v
python3 tests/check_repository.py
python3 -m platforms.linux.poc.validate --output work/routes-headless --source-revision "$(git rev-parse HEAD)"
# Optional: run from an authorized visible Linux X desktop terminal, as its user.
python3 -m platforms.linux.poc.validate --backend xephyr --manual --output work/routes-visible --source-revision "$(git rev-parse HEAD)"
```

For manual trials, identify alpha/beta by their visible identities/colors. Click
the prompted window and press Space once; avoid extra keys/auto-repeat. Repeat
10 times for each. The collector validates counters and both images after every
input; wrong target, repeated key, timeout or peer change fails the run. Note any
window-manager shortcut interception instead of changing system-wide input rules.
The JSON deliberately leaves parent observation `not-confirmed`: a collaborator
must separately attest that both windows were visible and independently changed.
This attestation still cannot mark physical ownership or remote media as passed.

Optional **disposable systemd host only**, after reviewing the local privileged
controller and verifying cgroup v2; this deliberately creates/destroys experimental
units, applies quotas and triggers an owned-workload OOM:

```sh
sudo env ANYDUALPLAY_HOST_POC=1 ANYDUALPLAY_LINUX_POC=1 python3 -m unittest discover -s tests -v
```

Acceptance for this bounded replay: all 20 target changes, zero peer changes,
peer survival after revoke, children reaped and reservations empty; privileged
suite additionally requires zero skips and its OOM/recovery assertions. Nonzero
exit or cleanup error is a failure to investigate, never a completed criterion.
Use a new output directory for each run. Record commit, distro/kernel/systemd,
virtualization/backend, actual command, exit/skip counts and owned PNG/JSON hashes.
Publish only sanitized probe outputs and explicit human observations. Never
publish X authority cookies, SSH data, private desktops, device serials or host logs.
Physical collaborators should inventory devices privately, define exclusive
assignments and disconnection/peer-survival trials before running any new adapter;
this protocol does not pretend that an unimplemented device adapter exists.

## PR review and ordered integration rehearsal

Reviewed immutable heads: #15 `25ff5cb7bc1c6a6fe6846905193fbd25373d6d04`,
#16 `f384def74ca15db109949248b6d091cf16160fa3`,
#21 `1a2c939f172c4608d26cab5551612bc45ebe0f0e`.
The current stack is main → #15 → #16 → #21 → #24.

Review fixes in `3c2bccd` / `215237d`:

- Idempotent successful stop avoids signaling a subsequently reused process group.
- Host close attempts both sessions after a stop failure, revokes input routing,
  keeps the failed reservation and ownership lock, and supports explicit retry.
  Start is denied during/after failed close. Regression tests inject stop failure.
- Memory-high assertion uses the actual OS page size, not an assumed 4096 bytes.
- Explicit host CI accepts the reviewed M001-B branch too. Root testing remains
  manual and allowlisted; it is deliberately skipped on PR events and main.

A dedicated local worktree branched from main
`5a336d76727750b7f63ec2d8161dd326c99e39fb` merged the four pinned heads in
order using `--no-ff`, without conflict or rewriting their histories. Rehearsal
commit `3b1b0284f13f330d4381c6f157d6fdb75eb44b92` has tree
`2f5310792ad30a87fc6924366cce0886cf58d096`, identical to M001-B source `215237d`.
Local rehearsal checks: 38 discovered, 29 passed, 9 Linux/privileged skips;
repository links, 13 design scenarios and whitespace passed. This verifies
composition and applicable Mac tests, not a Linux execution on the Mac.

Main requires strict `foundation` and resolved conversations, blocks force push
and deletion, and currently requires zero approving reviews. There were no
submitted reviews on the three inspected heads; this agent review is not an
independent maintainer approval. Existing successful checks do not transfer to a
new merge/base automatically.

For actual integration: merge #15 preserving ancestry, retarget #16 to main and
merge updated main into its branch, then obtain fresh checks/review resolution;
repeat for #21 and #24. Recheck immutable head/base and protections before each
merge. Do not squash the earlier PRs underneath their dependents, bypass required
checks or force-rebase another author's branch. Keep privileged runs restricted
to an explicitly reviewed branch; future main dispatch eligibility needs a
separate explicit workflow decision. This mission prepares integration; it does
not merge PRs or change protections. Physical/media gates remain open afterward.
