# Benchmark methodology

No hardware benchmark results are available.

Before collecting data, define workload, resolution, frame rate, codec/settings,
network conditions, session count, sampling duration, and acceptance targets.
Record non-identifying hardware/software versions, measurement tool versions,
warmup, repetition count, and measurement uncertainty. Distinguish glass-to-glass
latency from encode/network/decode timing and explain clock synchronization.

Report median/p95/p99 latency, jitter, loss, A/V sync, achieved frame rate,
CPU/memory/GPU/encoder use, admission failures, reconnect time, and cleanup time.
Compare one session to multiple independent sessions under controlled contention.
Retain sanitized raw observations and explain exclusions; never fabricate zeros
for unavailable measurements or infer end-to-end delay from component sums alone.

Use `result-template.json` as an empty schema example, not a result. Review logs
for private addresses, tokens, usernames, device IDs, and recordings before
publication. Keep private data out of the repository and Git history.
