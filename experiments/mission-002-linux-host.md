# Mission 002 — Linux host enforcement and restart recovery

Status: host-enforcement headless subset passed on Ubuntu CI on 2026-11-28.
Physical interactive validation remains pending. Research /
pre-alpha. This is a stacked change on Mission 001 (PR #15), not a merge of it.
Related: #5, #6, #7. No physical interactive support is claimed.

## Decision and privilege boundary

Use systemd transient services on an authorized disposable Ubuntu 24.04 host with
cgroup v2. Each owned workload runs under a different DynamicUser, private runtime
directory and private temporary/device namespaces. The privileged local controller
starts only alpha/beta within a validated random experiment token. One kernel file
lock serializes controller ownership, and a process lock serializes admission and
routing. No input listener, remote client, arbitrary workload path or public API is
provided. This controller is an experimental root tool, not a production daemon.

Aggregate unit limits: CPUQuota=20% of one core, MemoryHigh=204.8 MiB,
MemoryMax=256 MiB, MemorySwapMax=0 and TasksMax=32 for each session. All descendants,
including a test child calling setsid(), stay in the systemd control group.
KillMode=control-group and OOMPolicy=kill apply to the complete session. PrivateDevices
withholds host physical devices, so encoder capacity is explicitly zero/unavailable.
No host GPU/encoder ownership is inferred.

CPU admission units are now percent of one logical CPU (100 = one CPU), and memory
units are MiB. Discovery takes CPU affinity and ancestor cpu.max minima, available
system memory and ancestor memory.max minus current usage, then retains 512 MiB of
headroom. Discovery is a point-in-time conservative estimate, not a promise against
unrelated host allocations. Reservations cover only this controller's namespace;
other controllers/applications are not coordinated. SessionBudgets itself is unchanged.

Each controller needs its original 16-digit random hex token to recover its two
exact unit names. A restarted controller acquires the same lock, stops stale units
and removes their runtime directories before admitting new work. It revokes old
sessions rather than reconnecting them. It does not enumerate or stop unrelated
units. RuntimeMaxSec=120s bounds service lifetime when the controller/token is lost.
This timeout is configured but its complete two-minute expiry is not tested.

The owned graphics worker reuses Mission 001's X11 probe and local Session. Its
inner reference reservations/rlimits are separate from the outer aggregate cgroup
contract. Input commands and framebuffer hashes travel through a private local
file mailbox; root can observe both sessions. Dynamic users must not read each
other's authority file or signal each other's application. Root remains trusted.
This is not a verified hostile-code sandbox, filesystem confidentiality policy or
network security boundary. No physical input permission is granted.

## Reproduce

Use only a disposable authorized Linux machine; these tests intentionally create
root-owned transient services and bounded CPU/memory pressure. Only temporary owned source under /opt and runtime files under /run are created
and removed. No persistent user, boot service or host policy is installed. Do not substitute a normal shared host.

```sh
sudo apt-get update
sudo apt-get install --no-install-recommends -y python3 build-essential systemd xvfb xauth libx11-dev libxtst-dev
sudo env ANYDUALPLAY_HOST_POC=1 ANYDUALPLAY_LINUX_POC=1 python3 -m unittest discover -s tests -v
python3 tests/check_repository.py
```

CI is manually dispatched with the existing `ci.yml` workflow on branch
`mission/002-linux-host-enforcement`. The root host job never automatically runs
on pull-request events. It uses read-only repository permissions and no repository
secrets. The regular foundation and X11 headless PR jobs still run without opting
into host tests. No privileged Docker container or cgroup mount override is used.

Local availability: macOS cannot validate systemd. An existing Docker Linux engine
was inspected using a new disposable container with networking disabled; PID 1 was
`sh` and the cgroup filesystem was read-only. That is not a delegated systemd host.
No changes were made to its other containers, images or host cgroup settings.
The user confirmed macOS only and an important private Debian server accessible
by SSH. No SSH endpoint/credentials were supplied and no connection was attempted.
Stress/service-failure testing stays on disposable CI; SSH alone would not validate
physical displays/controllers. No authorized interactive Linux desktop is available.

## Predefined acceptance

- Two non-root service UIDs differ; cross-session auth-file reads and signal-0
  permission checks fail with PermissionError.
- Read actual cgroup files: CPU quota 20%, memory max 256 MiB, swap max 0, tasks max 32.
- Repeat ten graphical input/framebuffer trials per direction with no peer changes.
- Four concurrent duplicate starts fail; excessive admission fails without mutation.
- Two bounded eight-second CPU burners cause increasing nr_throttled; over a
  predefined two-second observation window each uses positive CPU time and less
  than 65% of one core (generous scheduling/period allowance, not a latency target).
- For the hard-limit test only, raise the owned unit's MemoryHigh to its unchanged
  256 MiB MemoryMax to isolate hard enforcement from soft throttling. Five owned
  child allocations of 72 MiB, explicitly written page by page, trigger actual aggregate OOM, preserve
  the peer, and permit fresh-session recovery. Record systemd Result=oom-kill.
- Killing/revoking one unit removes its cgroup, private runtime and setsid child;
  the other remains usable; reservations clear only after confirmed stop.
- A missing owned probe rolls back partially allocated service/runtime/reservation.
- Kill a real separate supervisor process with SIGKILL; services remain systemd-owned;
  a replacement with the same token removes both old cgroups before fresh admission.

Tests fail, rather than skip, when host execution is opted in without required
Linux/root/systemd/cgroup support. Physical display/controller evidence is a separate
pending criterion. Passing this host suite does not complete all M1 requirements.

## Dependency, privacy and evidence review

No new production package, copied upstream implementation or external asset is
introduced. Ubuntu systemd is an external host service manager (LGPL-2.1-or-later
core, component-specific GPL/LGPL and other notices); it is not linked or vendored.
The exact installed build is retained with the run package inventory and systemctl
version. Existing X.Org experiment licenses and action pins remain unchanged.
Production security/dependency approval is still pending. See docs/dependencies.md.

Artifacts contain only owned trial hashes, counts, aggregate resource observations,
systemd/kernel/software versions and pass outcomes. No cookies, full private paths,
service-user IDs, PIDs, mailbox content or hardware identifiers are published. Review
these generated records before committing a stable snapshot. No third-party research
attachment is added. Logs retain unittest names/errors; cookie contents are never logged.

Public sources checked 2026-11-28:
- [systemd resource controls (Ubuntu systemd 255 scope)](https://www.freedesktop.org/software/systemd/man/255/systemd.resource-control.html)
- [systemd execution identity/directories](https://www.freedesktop.org/software/systemd/man/255/systemd.exec.html)
- [systemd-run service creation](https://www.freedesktop.org/software/systemd/man/255/systemd-run.html)
- [systemd upstream licensing](https://github.com/systemd/systemd/blob/main/LICENSE.LGPL2.1)

## Remaining work and next mission

Keep #7 open for unavailable encoder/device capacity, broader resource contention,
external host coordination and longer recovery campaigns. Hardware validation still
needs an authorized Linux desktop, two physical input routes and visible independent
output. No purchase or PS5 work is authorized by this experiment.

Next proposed mission: transport authorization/lifecycle design (#2/#9), while
keeping physical Linux validation explicitly blocked on hardware access. Implement
no public network prototype before that design gate has testable requirements.

## Initial negative result

[First controlled run](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46151184827)
passed route separation, distinct-user denial, CPU contention, startup rollback
and real supervisor SIGKILL/reconciliation, but failed the aggregate OOM criterion.
The initial workload allocated zero-filled bytearrays without explicitly writing
pages, which can leave allocations lazily backed. The corrected workload writes
one byte per 4 KiB page before holding the allocations. This failure is retained
as negative evidence, not counted as a successful memory-enforcement test.

Subsequent runs [46151317081](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46151317081)
and [46151435365](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46151435365)
exposed EACCES when executing the staged C probe from /run. Sanitized traceback
confirmed failure at probe execution, before any pressure test. Staged executable
source now uses a temporary root-owned directory under /opt and checks the mount's
noexec flag; writable /run remains for runtime data only. No mount restrictions
are disabled or altered to make the test run.

[Run 46151542748](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46151542748)
restored graphical startup, user separation and restart tests after staging under
/opt, but the pressure test stayed active at MemoryPeak=249524224 bytes rather than
OOM. The configured MemoryHigh was throttling allocators before they reached the
256 MiB hard cap within the bounded workload lifetime. The hard-limit test now
explicitly raises only its owned unit's soft high to the unchanged hard maximum;
the normal two-session test still verifies the default 80% soft high. This isolates
two mechanisms instead of treating absence of OOM under soft throttling as proof
that MemoryMax is ineffective. No host-wide limits are changed.

## Verified execution and stable evidence

[Controlled run 46151678970](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46151678970)
verified source `e9def7ba47bda48ab6d7c1730d7dee350261567c`. All three jobs passed:
foundation, linux-poc and the explicitly dispatched linux-host-poc. The host job
ran 19 tests in 12.069 seconds, with zero failures and zero skips. Regular PR CI
executes the foundation/headless tests; its host job is intentionally skipped.
Local macOS checks pass 12 tests and explicitly skip seven Linux/host tests.

Scope observed: Ubuntu 24.04 x86_64, kernel 7.0.0-1020-azure, Python 3.12.3,
systemd 255.4-1ubuntu8.19. This is one disposable runner configuration, not Debian
or physical hardware support. The user confirmed access to an important private
Debian server via SSH in principle; it was not connected to or modified.

[Raw trial/resource records](evidence/mission-002/result.json),
[selected exact package revisions](evidence/mission-002/packages-selected.txt)
and [hash manifest](evidence/mission-002/SHA256SUMS) are retained in the repository.
Privacy review: only owned test hashes/counts, aggregate software/resource metrics
and pass outcomes; no cookies, UIDs/PIDs, tokens, private paths or user content.
The complete [artifact](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46151678970/artifacts/15265527977)
contains the full installed package inventory and expires after 14 days. ZIP SHA-256:
`58d4c467d4403b649a99ead62cf6ea9c15dbfa214bea4ef0d462a63173051c90`.
Subsequent documentation/evidence commits preserve the tested implementation;
regular PR checks also validate the final head.

Observed outcomes:
- Twenty directional graphical input/framebuffer trials passed under separate
  dynamic users; cross-user authority-file reads and signal-0 checks were denied.
- Both cgroups enforced 20% CPU quotas; 0.399354 and 0.404524 CPU seconds were
  consumed over 2.000076435 seconds wall time, with 20 throttled periods each.
  These are bounded CPU accounting observations, not end-to-end latency or fairness benchmarks.
- Normal services verified the 80% soft high, 256 MiB hard memory limit, zero swap
  and 32-task maximum in kernel control files. Initial charged memory was 14688256
  and 14446592 bytes, compared with 256 MiB reserved/enforced per service.
- The isolated hard-memory test reached exactly 268435456 charged bytes and
  systemd reported `oom-kill`; the other session accepted input and a fresh session
  could be started. Its temporary soft-high adjustment is recorded in the JSON.
- Real supervisor SIGKILL, same-token stale-unit revocation, fresh admission,
  partial startup rollback and empty final reservations/cgroup removal passed.
  A child that escaped its process group with setsid() was still reclaimed.

No encoder, physical input/output, audiovisual transport or hostile-workload
coverage is inferred. Task-limit configuration was read back; task exhaustion
was not exercised. Full 120-second expiry and lost-token recovery were not tested.
