# Phase 7C controlled software evidence

Source revision `845825eea689b8d2139573d38a5ca6ca56d8e432`. [GitHub Actions controlled run](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46646103094).

| Route | Frames / distinct sampled frames per client | Whole-request FPS | First decode (ms) | Received PCM bytes | Peak SDL queue (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: |
| IPv4 loopback | 180 / 179–180 | 28.79–28.89 | 536.4–563.0 | 577536–579584 | 24448–30720 |
| Private SSH across two Linux namespaces | 180 / 178–180 | 28.84–28.91 | 505.0–513.9 | 579584 | 26816–29504 |

Two concurrent unprivileged Qt clients per route. Each two-worker scenario
observed both selected persistent encoders within their expected cgroups,
verified four cold graphical starts and reclaimed the owned worker runtime.
The private route verified the two SSH forwards, wrong-session TLS certificate
denial and namespace teardown. The offscreen SDL sink reported zero discarded
PCM bytes for the measured first segment. Its observations do not measure
physical audio or A/V synchrony.

- [Loopback result](loopback.json) and [private SSH result](private-ssh.json)
- [Signed-archive codec packages](codec-packages.tsv) and [selected origins](codec-origins.txt)
- [Checksums](SHA256SUMS)

Each result retains per-frame Qt arrival times relative to the request.
Whole-request FPS includes initial buffering and shutdown. It describes
this short software replay and is distinct from input-to-photon timing.
Raw video, audio, certificates and approvals are outside the evidence bundle.
See the full CI artifact for dynamically resolved library paths and package notices.
