# Phase 6 — Console research and universal architecture

Research / pre-alpha. [Authorization](authorization.json),
[mission ledger](acceptance.json), [viability matrix and primary sources](../../research/phase-6-console-feasibility.md).

The native objective is independent titles on one physical console with
separate users, controls, video and audio. The reviewed PS4, PS5, Xbox One and
Xbox Series interfaces leave that requirement blocked. The PS4 desktop
emulator probe and the Linux placement experiment exercise separate routes.
Phase 7 requires new owner authorization.

## Execution capabilities

| Workload route | Admission and evidence |
| --- | --- |
| Linux owned probe | Existing Xvfb and PulseAudio loopback path through the session engine. |
| Game Boy via mGBA or Gambatte on Linux | One owned emulated program per host process, fixed lab reservation, private X display, virtual Space-to-A input, MJPEG and PCM. |
| PS4 guest via desktop shadPS4 | Stand-alone CPU-only research probe. Streamable PS4 requests are rejected. |
| Native PS4, PS5, Xbox One and Xbox Series S/X | Explicitly denied by the placement API. A supported vendor execution and routing contract is required. |
| PS5, Xbox One and Xbox Series emulation | Explicitly denied. Current candidates are research entries. |
| Remote Play and screen mirroring | Separate vendor or display functions. The placement API rejects both selectors. |
| Physical pads, GPU quotas, hardware encoding and per-title save integration | No corresponding capability in the lab placement API. |

The capability surface is the exact workload adapter, three software routes,
and a fixed `Budget(1, 640, 0)` reservation per owned X11 slot. That reservation
is existing lab bookkeeping. The separate emulator child inherits the
supervisor's per-process CPU, address-space, file and core-dump limits. It has
a 1,536 MiB virtual address-space ceiling independent of the bookkeeping
value. There is no aggregate host quota or hostile-code isolation claim.

## M039 desktop PS4 probe

The test generated [an original x86-64 ELF](../../platforms/emulation/ps4_probe.py)
and booted it as a guest in the SDL build of
[shadPS4 v.0.21.0](https://github.com/shadps4-emu/shadPS4/releases/tag/v.0.21.0)
on GitHub-hosted Ubuntu 24.04. The workflow verified the full release ZIP's
SHA-256 before extraction. It used an empty disposable profile, a private Xvfb
display, software Vulkan and the emulator's null GPU setting. The owned code
calculates an integer result and invokes the emulator exit callback if the
result matches the fixture. The observer requires that callback and checks
child teardown. It uses no SDK, boot firmware, native console packaging or
commercial guest content. GPU output, physical input, sound, account state and
second PS4 guest concurrency are outside this CPU experiment. The [PS4 evidence](../../experiments/evidence/phase-6/ps4-owned-guest.json)
records the guest hash, callback and process cleanup.

## M043 and M044 lab design

The non-root Linux host uses the existing `SessionEngine`, reservations,
X11 supervisor, PulseAudio monitor and `LabServer` TLS/pairing/epoch protocol.
The [emulator adapter](../../platforms/emulation/retroarch.py) chooses a fixed
distro core by capability and launches an external RetroArch process in
the owned session. The [ROM generator](../../platforms/emulation/game_boy_probe.py)
writes the original GB program at runtime. The two variants emit different
audio frequencies and palette states. Only a client's assigned display
receives its virtual button. Emulator audio is captured from the assigned
PulseAudio sink, with the usual host tone generators disabled.

The [hybrid coordinator](../../core/hybrid.py) accepts operator-approved slots
for exact workloads and owner labels. The host operator starts each workload
and issues a one-use pairing code. The coordinator atomically claims the first
matching slot, delegates authentication to the host, and provides a connected
Python client or a short-lived pairing handoff to the existing Qt SDK. Routes
are direct to the selected host. There is no broker listener, new protocol,
remote command execution, auto-discovery, or post-failure migration. If pairing
becomes uncertain, the offer is consumed and the administrator can revoke it
at the originating host before issuing a new code.

The replay launches distinct Linux host processes on one hosted runner.
For work across machines, an operator can establish a separate authorized,
authenticated private tunnel that maps each host's loopback port to a unique
local loopback port. Transport still requires the matching host certificate
and one-use code. Physical machines or a real tunnel have yet to be verified.
This is controlled placement of provisioned slots, with automatic provisioning
and distributed inventory intentionally outside the current contract.

### Observed loopback results

The [passing run](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46281368619)
started two independently supervised RetroArch processes with the mGBA and
Gambatte packages on one GitHub-hosted runner. Both Python clients received
30 MJPEG frames and ten 100 ms PCM chunks over TLS 1.3. mGBA produced a median
440 Hz tone and Gambatte 1,030 Hz. Each client's Space input changed only its
own guest display. Revoking the first grant denied its media and left the peer
available. Both lab processes reported clean exit. Requests for every
unimplemented mode and a mismatched owner were rejected.

The Qt desktop client claimed a fresh approval for the mGBA host and received
30 frames and 96,000 PCM bytes through the existing SDK. It queued those bytes
in SDL's dummy output with zero explicit queue drops, acknowledged input after
reconnect, and completed host-side revocation. Physical playback is still open.
The [retained records](../../experiments/evidence/phase-6) include package versions,
sample metrics, both successful jobs and an earlier input failure.

### Reproduce the hybrid replay

Use an authorized disposable Ubuntu 24.04 x86-64 Linux host. The two workflow
jobs list the distro dependencies and the shadPS4 release checksum. Build the
shared client in that environment for the optional SDK replay.

```sh
python3 -m streaming.phase6_trial --output work/phase6-emulators \
  --source-revision "$(git rev-parse HEAD)" --native-binary work/phase6-native/anydualplay
python3 -m core.release_gate --feature v0.1
```

For a single manually approved emulator session, run the interactive lab host
and keep its console private. Use its URL, public certificate and one-use code
with the existing shared desktop client.

```sh
python3 -m streaming.local_host --sessions 1 --duration 120 --workload game-boy-mgba
# On the host console: approve alpha
```

For coordinator integration from a trusted local process, build a
`HostSlot` from the approved endpoint, certificate, workload and operator-known
owner; use `HybridCoordinator.approve_slot` with the host code. Use
`place(owner, workload, required=...)` for a live Python client, or
`claim(owner, workload, required=...)` for the native client's private input.
The code and any bearer token are ephemeral credentials. Avoid persisting or
logging the configuration payload.

## Prior gate status

Phase 5 [PR #60](https://github.com/JusticeGG-dev/AnyDualPlay/pull/60) was
merged after the required check, normal PR jobs and the exact-head controlled
replay passed. See the
[PR checks](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46279362615),
[controlled replay](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46279358792)
and [post-merge CI](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46280235890).
The final replay's cgroup and third-party playback steps fail
when their required observation is missing. Retained evidence and criteria
from earlier phases still apply, and the v0.1 evaluator remains blocked on
physical interactive routes, GPU enforcement, physical controller ownership,
physical audio/sync, end-to-end video measurements and game save integration.

The physical test protocol and prerequisites by model are in the
[console research](../../research/phase-6-console-feasibility.md#physical-acceptance-protocol).
