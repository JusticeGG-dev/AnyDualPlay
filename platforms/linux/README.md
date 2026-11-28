# linux platform track

Status: research / pre-alpha. Compatibility is **not demonstrated**.

First implementation target; no hardware integration tested. Evaluate documented display/session APIs, device access, GPU/encoder sharing, cgroup limits, input separation, and cleanup.

## Required evidence before a support claim

Record device/OS version, public API sources, permissions, exact reproduction
steps, workload/session count, independent input routes, measured resource use,
cleanup/failure behavior, and sanitized raw evidence. Record unsupported paths
as explicit blockers. Never commit secrets or proprietary platform material.

A bounded [two-session X11 headless PoC](../../experiments/mission-001-linux-poc.md)
now passes Ubuntu CI. This does not establish physical hardware or production
Linux support.

[Mission 002](../../experiments/mission-002-linux-host.md) verifies systemd/cgroup-v2
host enforcement, separate users and restart recovery in controlled Ubuntu CI.
No Debian, physical-device or production support is inferred from that run.
