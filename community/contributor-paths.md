# Contribution paths

AnyDualPlay is a Linux-first research / pre-alpha project. A first contribution
can be a bounded reproduction, a measurement plan, a documentation improvement,
or a well-described blocker. Search existing issues before starting. Use
English for issues, pull requests and official documentation.

## Physical Linux volunteers

For the future validation campaign, tell us what you can bring to a scoped
test using equipment you already have. A single Linux desktop, laptop, or
mini PC is useful for inventory and loopback preflight. We also need setups
with two GUI client devices, two physical controllers, and physical audio
outputs. AMD, NVIDIA and Intel graphics are all recruitment priorities. Steam Deck owners can help plan a SteamOS test.

Reply in [GitHub Discussions](https://github.com/JusticeGG-dev/AnyDualPlay/discussions/65)
with the distro and kernel, GPU family and driver, available peripherals and
one test you could help with. Read the
[hardware collaborator protocol](../docs/phase-7a/hardware-protocol.md)
before agreeing a test with a maintainer. The
[integrated Phase 7B host](../docs/phase-7b/report.md) provides the operator
route. Agree the exact revision and scope before scheduling a physical run.

| Specialty | Difficulty | First contribution and deliverable |
| --- | --- | --- |
| Documentation and QA | Starter | Check an evidence link, reproduce a documented setup step, or compare the result schema with an existing report. Record the revision and the smallest correction. [Research provenance](../research/README.md) · [Evidence planning](https://github.com/JusticeGG-dev/AnyDualPlay/issues/8) |
| Linux host and input | Intermediate for lab reproduction · Advanced for kernel enforcement and physical devices | Reproduce the headless two-session run using owned workloads. Describe input routing, peer continuity and cleanup. For an agreed physical run, record device assignment and hotplug separately. [Installable Linux lab](../docs/phase-7a/linux-lab.md) · [Device ownership](https://github.com/JusticeGG-dev/AnyDualPlay/issues/32) |
| AMD graphics | Intermediate for inventory · Advanced for enforcement | Record GPU class, amdgpu/Mesa and VA-API capabilities with a sanitized driver inventory. If the agreed route is available, collect a bounded VCN observation and describe what the driver actually enforced. [GPU issue](https://github.com/JusticeGG-dev/AnyDualPlay/issues/30) |
| NVIDIA graphics | Intermediate for inventory · Advanced for enforcement | Check the documented driver and NVENC/NVDEC capabilities on an authorized machine. Propose a reproducible measurement before requesting adapter work. [GPU issue](https://github.com/JusticeGG-dev/AnyDualPlay/issues/30) · [Video evaluation](https://github.com/JusticeGG-dev/AnyDualPlay/issues/42) |
| Intel graphics | Intermediate for inventory · Advanced for enforcement | Record GPU generation, i915 or xe and media-driver versions. Document VA-API/Quick Sync availability, then identify a way to measure hardware use and interference across two authorized workloads. [GPU issue](https://github.com/JusticeGG-dev/AnyDualPlay/issues/30) |
| Streaming and A/V | Intermediate for methodology · Advanced for instrumentation | Draft an input-to-photon and A/V sync procedure with a shared timebase, known sample count and reproducible workload. Report the environment and measurement uncertainty. [Benchmark method](../benchmarks/README.md) · [Latency issue](https://github.com/JusticeGG-dev/AnyDualPlay/issues/41) |
| Steam Deck and SteamOS | Intermediate | Plan a matrix for LCD/OLED and SteamOS versions, desktop and gaming modes, Steam Input, suspend/resume, and decoding. Record unsupported or unavailable cases. [Steam Deck case](https://github.com/JusticeGG-dev/AnyDualPlay/issues/49) |
| Defensive security | Advanced | Review trust, pairing and revocation, dependency provenance, or evidence sanitization. Share design suggestions in the appropriate issue. Report vulnerabilities privately. [Threat boundaries](https://github.com/JusticeGG-dev/AnyDualPlay/issues/2) · [Security policy](../SECURITY.md) |
| Desktop emulation | Intermediate | Reproduce one owned Game Boy guest with a versioned core. Observe input, media and cleanup. Use shareable test content and record the guest's provenance. [Phase 6 evidence and method](../docs/phase-6/report.md) |
| Authorized console development | Advanced | Review public vendor documentation by model and execution mode. Identify explicit support or a blocker for independent title lifecycles, users and I/O. Native hardware work requires vendor and project authorization. [Console research](../research/phase-6-console-feasibility.md) |
| Game-save integration | Advanced | Propose a test using two authorized game profiles. Define how to observe save and restore, wrong-owner denial, and recovery after interruption. [Save management](https://github.com/JusticeGG-dev/AnyDualPlay/issues/35) |

## Before a test

1. Read [CONTRIBUTING](../CONTRIBUTING.md) and the [code of conduct](../CODE_OF_CONDUCT.md).
2. State the issue, intended test, non-identifying environment, expected outcome
   and what you can measure. Agree the revision, boundaries and stop conditions
   before using hardware.
3. Use a disposable environment and owned or explicitly authorized workloads,
   hardware, accounts and networks. Start with loopback and use approved private
   routes for multi-device work. Preserve proprietary firmware, keys, restricted
   SDKs and copyrighted test content outside submissions.
4. Report the exact revision, versions, test scope, result, limitations and
   cleanup. Remove credentials, device identifiers, private paths and raw logs
   before sharing. Report any suspected cross-session exposure through the
   [private security route](../SECURITY.md).

A successful software run can establish a software observation. Physical
controller ownership, audio/video synchronization, GPU enforcement and
game-save acceptance require evidence from their scoped test setups.
