# Mission 001 — Linux Proof of Concept

Status: headless subset passed on Ubuntu CI on 2026-11-28; full M1 remains open.
Research / pre-alpha. This is the headless subset of roadmap M1, not completion
of M1 or the full protocol in linux-independent-sessions.md.

## Reproduce on an authorized Ubuntu 24.04 disposable environment

```sh
sudo apt-get update
sudo apt-get install --no-install-recommends -y python3 build-essential xvfb xauth libx11-dev libxtst-dev
ANYDUALPLAY_LINUX_POC=1 python3 -m unittest discover -s tests -v
python3 tests/check_repository.py
```

Run from the repository root. No device access or host configuration changes are
needed beyond installing test packages. CI uses the same commands on a temporary
Ubuntu runner. macOS runs skip the three Linux integration tests explicitly; those
skips are not Linux evidence. CI opts in and fails on missing tools or non-Linux.
The owned C application is compiled with warnings as errors and linked to the
reviewed system X11/XTEST libraries. Each session opens its own 320x200 server,
private authority file, process group, input route, event log and framebuffer.
Alpha is red and beta is blue; key presses advance a visible white counter bar.

The integration suite is also the runnable lifecycle example. `Session.start()`,
`command()`, `reap()` and `stop()` implement allocation, routing, failure detection
and teardown. A live trusted controller must poll `reap()` and stop sessions in a
`finally` block (the suite registers unconditional cleanup). It deliberately
accepts only the two owned workload identities.

## Acceptance and evidence

| Criterion | Automated evidence | Scope |
| --- | --- | --- |
| Two independent graphics workloads | Separate X displays/PIDs/groups, ID pixels | Real X11 headless |
| Independent input and output | 10 trials per direction, target log/frame changes, peer log/frame unchanged | Synthetic XTEST input, raw framebuffer output |
| Authorization route binding | Foreign and missing X cookies rejected | Local X server authorization only |
| Admission | Third reservation and duplicate rejected without mutation | Existing thread-safe bookkeeping, not host capacity discovery |
| Limits | Actual excessive allocation rejected; inherited address-space, CPU-time, file-descriptor caps | Per process, not aggregate cgroups |
| Crash and revoke | Crash app and display independently, continue beta, recover alpha; revoke alpha while beta remains usable | Trusted supervisor remains alive |
| Partial failure | Missing workload executable rolls back X server, cookie and reservation | Startup error |
| Cleanup | All owned child handles exited; auth removed; reservation snapshot empty | Normal supervisor cleanup |

CI publishes `linux-poc-headless-evidence`: result.json with 20 raw trial records,
owned-workload PPM images, exact distro package inventory and dependency copyright
records. A failed test fails the job; success-only evidence upload cannot make a
failed run appear accepted. Evidence is retained for 14 days; stable sanitized
results and run references will be committed after review. No secrets/auth files,
private logs, user screenshots or hardware identifiers are collected. The only
images contain our own test pixels. Review: generated artifacts are approved for
publication for this experiment; no external research attachments are involved.

## Limitations and next mission

See [ADR 0002](../docs/decisions/0002-linux-headless-poc.md) for boundaries and
cleanup failure modes. No physical display, controller, GPU, encoder, audio,
remote client, performance benchmark, hostile workload or supervisor restart has
been validated. CPU/memory pressure and aggregate cgroup enforcement remain open.
Original PDFs remain unavailable under #1 and are not needed for this bounded test.
No PS5 work is performed.

Next: Mission 002 — Linux host enforcement and interactive validation, covering
#7 and the remaining #5/#6 criteria: delegated cgroup/service lifecycle, separate
users/device policy, forced supervisor death/reconciliation, measured contention,
and visible two-session control on an authorized Linux host. Transport follows
its own #2/#9 design gate. Mission numbers are work packages, not a fixed count
or promise that all platform feasibility questions have positive answers.

## Executed result (2026-11-28)

[Verified run 46150221083](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46150221083)
tested source `e275b8499d6a2c9542fba8616d299fcd26d4939d`: foundation and
linux-poc both passed. Linux ran 14 tests, zero failures and zero skips in
2.031 seconds. Local macOS ran 11 model tests with three explicit Linux skips.

The Ubuntu 24.04 x86_64 runner reported kernel 7.0.0-1018-aws and Python 3.12.3.
The [sanitized raw trial records](evidence/mission-001/result.json),
[selected installed revisions](evidence/mission-001/packages-selected.txt),
[hash manifest](evidence/mission-001/SHA256SUMS), and losslessly converted initial
[alpha](evidence/mission-001/alpha.png) / [beta](evidence/mission-001/beta.png)
framebuffer images are retained in the repository. Images show initial identity,
not video or a physical screen; movement/separation assertions are in the test.
Visual review confirmed only owned workload labels, solid backgrounds and bars.
No cookies, personal content or hardware identifiers occur in these files.

The complete [run artifact](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46150221083/artifacts/15265900855)
includes original PPMs, full package inventory and X.Org package copyright texts.
Artifact ZIP SHA-256:
`0dd31dfec1fb472ebb38a24dd1b999749ce2d7d0a8accc32c1bba7eb2edfe52f`.
Artifact retention is 14 days. Later documentation commits do not change the
source tested in this evidence snapshot; PR CI also rechecks the final head.

Observed: all 20 directional trials passed, foreign/missing-cookie connections
were rejected, application and display crashes were reaped, beta accepted input
after each interruption/revocation, startup failure rolled back, excessive memory
allocation was rejected, and final reservations were empty with children exited.
Remaining full-protocol criteria are explicitly unverified, including aggregate
CPU/memory/encoder contention, fairness, physical input/media and restart recovery.
