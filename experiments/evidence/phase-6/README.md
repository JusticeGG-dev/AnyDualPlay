# Phase 6 runner evidence

The files are the sanitized JSON observations uploaded by standard Ubuntu
24.04 GitHub-hosted jobs. `source_revision` is the checked-out PR test
revision recorded by the workflow. See the [SHA-256 manifest](SHA256SUMS).

| Record | GitHub Actions job | Result |
| --- | --- | --- |
| [PS4 guest](ps4-owned-guest.json) | [ps4-owned-guest](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46281368619/job/141404093623) | The standalone guest reached its CPU callback in shadPS4 and the emulator process was reaped. |
| [Hybrid emulator replay](emulator-hybrid.json) | [emulator-hybrid-loopback](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46281368619/job/141404093601) | Two independent software media and input routes on separate lab host processes, targeted revocation, native Qt replay and host teardown. |
| [Intermediate input failure](emulator-input-intermediate.json) | [previous emulator-hybrid-loopback](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46281138229/job/141403341727) | Both media routes produced data. The first input request received HTTP 503 before the final window resolution change. |

The passing records used the PR test revision
`9f774cba801f6df083d54d7cc40919f6c0412789` for head
`7a305c274b44406fd611c97c658beff2db320e45`. The runs cover software
observations inside disposable Linux runners.
