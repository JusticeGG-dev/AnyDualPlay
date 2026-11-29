> Historical Phase 2 delivery snapshot. PR #25 was subsequently reviewed and merged
> with successful main CI. The owner explicitly authorized Phase 3 while retaining
> every pending criterion; see the [current streaming report](../phase-3/report.md).

# Phase 2 M007–M016 — functional Linux subset and remaining gates

2026-11-28. Research / pre-alpha. PR #25. **Phase 2 is partial; no v0.1 release or
Phase 3 is authorized.** The owner explicitly authorized this phase despite M001
remaining partial. The [authorization record](authorization.json) preserves that
change; [M001 criteria](../phase-1/acceptance.json) remain present and incomplete.
Physical/GPU/audio/controller/streaming evidence is mandatory for accepting the
corresponding functionality and releasing v0.1, not silently waived by this work.

## Implemented code and actual integration

`core/engine.py` supplies a platform-neutral backend protocol and serialized local
session engine. It reserves the existing `SessionBudgets`, starts the platform
backend, authorizes owner-bound capability handles, routes input/frame output,
reaps exited sessions and retains reservations if backend cleanup is unresolved.
Routing is revoked before cleanup; close attempts every session and can be retried.
Capability values are process-local secrets, never written to retained evidence.
Trusted local callers assert the owner label; this is not remote authentication.

`platforms/linux/host/backend.py` adapts the existing HostController, worker,
DynamicUser and cgroup controls. It does not duplicate the process/resource
supervisors. Linux runs two owned test workloads (alpha/beta), not arbitrary games
or an arbitrary number of sessions. CPU units in this adapter are percent of one
CPU; RAM is MiB. The engine and actual controller each enforce admission against
their declared/host-discovered capacities. GPU/encoder requests and unavailable
required capabilities are denied before workload allocation. There is no invented
GPU capacity, hardware backend or driver validation.

`core/routes.py` assigns exclusive **virtual** input/PCM endpoints to a session.
A bound input endpoint reaches the real owned X11 application through the existing
XTEST control. Software PCM is fixed 48 kHz signed 16-bit little-endian stereo,
at most 2048 frames/chunk and four queued chunks; a full queue raises backpressure.
This is byte routing, with no audio capture, playback, mixing, clock or A/V sync.
Revoke/teardown denies access and removes routes after confirmed process cleanup.
Physical device paths are rejected, not passed through to the host.

Actual worker frames are converted to owned PNGs and returned with session ID and
increasing per-session sequence. The helper accepts only the exact 320×200 owned
PPM format. This is a local snapshot path, not a live encoded/network video stream.
No transport, codec, remote client, physical display or latency compatibility is
introduced. There are no new third-party runtime dependencies.

`core/saves.py` writes private per-owner slots (0–7, at most 1 MiB each) with
exclusive temporary files, fsync, atomic replacement and directory fsync. Dir-relative
no-follow opens reject symlink selection; interrupted replacement preserves the
old save. A fresh session for the same owner reads its saved state, while another
owner cannot select that namespace through the API. This is service-owned local
storage, not a defense against another process with the same service UID, a cloud
service, encryption-at-rest claim or a game-format integration. Game processes do
not receive access to the store; no third-party save directory was modified.

## Per-mission result

All ten missions are tracked in the [acceptance record](acceptance.json); none is
closed as fully complete merely because a software subset passed.

| Mission / issue | Verified functional subset | Remaining work / blocker |
| --- | --- | --- |
| M007 / #26 | Backend protocol, local owner capabilities, admission/lifecycle and actual Linux adapter | Only two owned Linux workloads; no universal app/platform support |
| M008 / #27 | Independent processes, peer survival, startup rollback, reconciliation and cleanup reused | Arbitrary application/game launch not implemented |
| M009 / #28 | Cross-session authorization denial and real DynamicUser file/signal separation | No remote identity, persistent-account backend or hostile-code boundary |
| M010 / #29 | CPU admission and real cgroup quota/throttling/contention | Fixed start-time quotas; no live tuning or general host performance acceptance |
| M011 / #30 | Unsupported GPU/encoder requests denied before allocation | **Blocked:** no available authorized Linux GPU/driver/encoder evidence |
| M012 / #31 | RAM admission, aggregate hard/soft limits, OOM peer survival and recovery | No live resizing or broader physical-host capacity acceptance |
| M013 / #32 | Exclusive virtual endpoints, actual per-session XTEST delivery, revoke/reuse | **Physical adapter, exclusive ownership and hotplug blocked** |
| M014 / #33 | Bounded separate PCM queues, peer denial and backpressure | **Capture/playback devices and sync measurements blocked/pending** |
| M015 / #34 | Actual distinct PNG routes, identities/sequences, 20 separation trials | Encoding, network streaming, physical scanout and end-to-end measurement pending |
| M016 / #35 | Atomic bounded owner slots; failure preservation and session-restart persistence | Third-party game formats, access/mount integration and migrations pending |

## Reproducible execution

Use a reviewed checkout on an authorized **disposable Ubuntu 24.04 systemd/cgroup-v2
host**. The existing host protocol/dependency inventory applies. Never run these
pressure/root tests on the important private Debian server. There was no SSH
connection, Mac guest startup, console action, hardware change or expense.

```sh
# Pin functional source; later report-only changes do not rewrite this evidence.
git checkout --detach 9caa273ab93dfe02bbc201d0a59440425ed1a60b
sudo apt-get update
sudo apt-get install --no-install-recommends -y python3 build-essential xvfb xauth xserver-xephyr libx11-dev libxtst-dev
python3 -m unittest discover -s tests -v
ANYDUALPLAY_LINUX_POC=1 python3 -m unittest discover -s tests -v
# Explicit owned-workload OOM/process-control opt-in, disposable host only:
sudo env ANYDUALPLAY_HOST_POC=1 ANYDUALPLAY_LINUX_POC=1 python3 -m unittest discover -s tests -v
# Functional engine demonstration, refuses to overwrite an existing output:
sudo python3 -m platforms.linux.host.demo --output work/phase2-new-demo --source-revision "$(git rev-parse HEAD)"
python3 tests/check_repository.py
# Returns exit 2 with the mandatory unmet evidence; v0.1 must remain blocked:
python3 -m core.release_gate --feature v0.1
```

The demo compiles our probe, creates only its random exact service namespace,
executes 20 directional frame/input trials, writes owned PNGs, checks software PCM,
GPU rejection, save persistence across a session restart, peer survival and empty
engine/host reservations plus virtual routes. It cleans its owned source/runtime
when cleanup succeeds; unresolved cleanup is an error and retains recovery source.
No app-store/game assets or private recordings are needed. A live capability must
not be exported as an artifact. Retain only the allowlisted JSON/own PNG outputs.

## Evidence and validation limits

[Controlled run 46182584209](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46182584209)
executed source `9caa273ab93dfe02bbc201d0a59440425ed1a60b`:

- **48/48 passed, zero skips** in the explicit disposable systemd job, including
  the actual engine/backend, legacy contention/OOM/restart tests and software tests.
- Normal Linux: 43 passed, five privileged tests deliberately skipped.
- Foundation: 38 passed, ten Linux/privileged tests deliberately skipped.
- 13 design scenarios passed; repository checks passed.
- The separate executable demo passed all 20 trials; peer survived revocation,
  owner save persisted after session restart, GPU request was denied, and every
  engine/host reservation and virtual route was released.

The [durable evidence bundle](../../experiments/evidence/phase-2/run.json) includes
separate demo/host records, four owned PNGs, selected distro versions and SHA256SUMS.
The host record includes all existing enforcement/recovery trials plus 20 actual
engine route checks. Full mutable package inventories remain in CI artifacts with
14-day retention. These are actual headless Linux observations; core failure-path
unit tests use an explicit fake backend and are not reported as OS evidence.

The executable [feature/release gate](../../core/release_gate.py) reads
[gates.json](gates.json), requires passing results with evidence for every named
criterion and returns failure for unknown or unmet gates. The local engine
criterion passed; physical routes, GPU, controllers, audio, video measurements
and game-save integration still prevent their feature acceptance and v0.1. Gate
records are reviewable evidence, not an automatic verifier of external hardware.

## Authorized precursor integrations

Each PR was merged only after its current checks passed; each resulting main CI
was observed successful before the next merge. Updated dependent branches merged
main without history rewrites, squash, forced push or protection changes.

| PR | Merge commit on main | Successful post-merge CI |
| --- | --- | --- |
| #15 | `1a621b07c6193e5404a38ef64149d410af625294` | [46182000234](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46182000234) |
| #16 | `5e2b28ce8271bed4ff464e93b58d11f946aa1e2c` | [46182237472](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46182237472) |
| #21 | `57d44ff5b497f93d291846d6823cebc26b23cc61` | [46182413020](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46182413020) |
| #24 | `9e0ad0ecc6126505c97f318959adf28418bb34a9` | [46182611403](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46182611403) |

Main retains strict required `foundation`, conversation resolution and force-push/
deletion restrictions. No independent maintainer approval was invented. The new
Phase 2 work is reviewable in PR #25; authorization of the four precursor merges
is not reported as a completed merge of this new PR. Phase 1/M001 remain partial.
Phase 3 has not started and needs a new explicit owner decision.
