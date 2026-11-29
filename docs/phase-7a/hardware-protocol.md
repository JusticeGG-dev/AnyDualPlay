# Hardware collaborator protocol

Use owned workloads, authorized collaborators and an expendable Linux host.
Record the reviewed commit, kernel and distro, host and client models, graphics
driver and render node, display mode and refresh, audio devices and settings,
controller models and assignments, CPU/RAM and agreed stop thresholds. Record
the exact routes and packages. Export only test traces and aggregate
measurements. Keep keys, codes, network addresses, serial numbers, private
screenshots and raw logs out of the submitted bundle.

## Package A — approved Linux interactive route

Install the [Linux lab](linux-lab.md) on the host and both GUI clients. First
complete a local preflight using the two colored workloads. Begin the physical
session with both client devices on an authorized private network. A collaborator
with a pre-existing private SSH route can forward the host's loopback port over
that route. Verify the SSH host key out of band and keep both bind addresses
loopback:

```sh
ssh -N -T -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=yes \
  -L 127.0.0.1:"$adp_client_port":127.0.0.1:"$adp_host_port" "$adp_authorized_ssh_host"
```

Copy only the public host certificate through a trusted operator channel.
Compare the SHA-256 certificate fingerprint before entering a code.

```sh
openssl x509 -in "$adp_public_certificate" -noout -fingerprint -sha256
```

Pair each client with a different approval. Compare input, visible output and
audio concurrently. Test re-pairing, rejection of an untrusted certificate and
a previously used code, network interruption, stale epoch rejection, revoke a
single session and verify peer continuity. Repeat with both routing directions.
Record each operation as observed, failed or blocked, with measured timing.
The 300-second host limit bounds each prototype run. Record separate cold
starts and interrupted attempts. Continuous multi-hour qualification requires
a longer-lived backend and cannot be inferred by adding disconnected runs.

## Package B — physical devices and resource limits

- **GPU enforcement.** Identify the authorized render node and CPU/RAM/device
  budgets. Collect driver and kernel readback with two active workloads. First
  run the bounded VA-API probe described in the [Phase 5 report](../phase-5/report.md).
  Then require a concrete driver-level control that denies over-budget
  admission or enforces a quota under sustained contention, with before/after
  device ownership, observed effects and clean recovery. A single encoded
  frame or the CPU/RAM test cannot satisfy the GPU criterion.
- **Controller ownership.** Assign two physical controllers to distinct
  sessions. Verify cross-session denial, hotplug, disconnect/reconnect,
  reassignment after revoke and preservation of peer control. Record independent
  host and workload event counters. The present client offers session-bound
  Space input and SDL navigation. Mark exclusive physical ownership blocked
  until an adapter is available.
- **Audio and sync.** Send different per-session tones, then run an owned
  workload producing a paired visual flash and audio transient. Verify physical
  outputs, bleed rejection and mute/recovery. Use one synchronized instrument
  or a recording with a shared timebase. Report median and p95 A/V offset and
  jitter, drops, duration and device route.
- **Video.** Capture both displays with a common reference or high-speed
  recording of an input cue and visible response. Record resolution, FPS, codec,
  encode/decode mode, display refresh, transport, frame drops, and median/p95/p99
  input-to-photon latency from raw samples. Repeat under controlled concurrent
  motion and a documented network condition. Existing 320×200 and 640×400
  software results can anchor setup comparisons.
- **Game saves.** Use two owned game profiles with distinct state. Create
  recognizable in-game saves, stop/restart, load each profile and confirm its
  observed state. Test wrong-owner denial, interrupted write or replacement and
  recovery. Capture game/version and before/after checksums for approved files.
  The storage API replay alone leaves the game integration criterion open.

Before testing, agree on device-specific thermal, power and error limits and
stop if either route crosses them. Report the first failure and the cleanup
outcome as well as successes. A submission can use [result-template.json](result-template.json)
with raw numeric measurements attached privately after
[privacy review](../../research/privacy-review.md).

## Package C — native console research and emulation

For PS5, PS4, Xbox One and Xbox Series S/X, use the evidence checklist in the
[Phase 6 feasibility report](../../research/phase-6-console-feasibility.md).
Use public documentation until vendor authorization and a documented
multi-title route exist. Only an already approved environment can generate
native evidence for independent title lifecycles, users, input, media,
resource control and recovery on the exact device and mode. This campaign
requires no console modification. Desktop guest outcomes belong in the
emulation track. Two host processes on one runner belong in the hybrid lab
track. Two physical hybrid hosts require separate host identity, approval
and measurements.
