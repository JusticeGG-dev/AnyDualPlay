# Linux independent-session experiment

Status: planned. No execution or successful result is claimed.

## Hypothesis

A Linux host can run two independently controlled interactive workloads with
separate output/input routes and bounded resource ownership using public APIs.

## Protocol

1. Record hardware, distribution, kernel, display stack, GPU driver, encoder,
   workloads, public API references, and licensing decisions.
2. Select and document the OS isolation/display primitive; do not equate process
   separation or model budgets with input/display security isolation.
3. Start two authorized workloads with distinct session identities, input devices
   or virtual input routes, display/audio routes, and enforced resource limits.
4. Send distinguishable input to each; verify the other workload does not receive
   it. Verify media routes never cross. Record at least ten repeated trials.
5. Apply CPU, memory, and encoder contention; observe quota rejection, bounded
   queues, fairness, and recovery. Compare requested versus actual resource use.
6. Disconnect, revoke, crash, and terminate one session; verify the other remains
   usable and resources of the terminated session are actually reclaimed.
7. Repeat and publish sanitized measurements using the benchmark methodology.

## Acceptance

Both independent routes work repeatedly; no observed cross-input/media; actual
OS resource limits and cleanup are demonstrated. Report latency and failure data,
not just a video. Define performance targets before running; do not select a
threshold after seeing results. Any failed criterion makes the result partial or
inconclusive. Console and other OS support cannot be inferred from this experiment.
