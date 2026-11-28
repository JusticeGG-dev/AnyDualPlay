# Mission 001 — Linux Proof of Concept

Status: implemented; CI execution evidence is recorded below after execution.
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
