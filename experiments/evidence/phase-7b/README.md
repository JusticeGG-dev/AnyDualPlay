# Phase 7B evidence

These sanitized records came from the [explicit hosted run](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46353094507)
of source `7c4f34624689b9d7c48d971296669b2525198f47`.

| Record | Observed test scope |
| --- | --- |
| [Two sessions](integrated-2.json) | Concurrent TLS media, separate service users and budgets, local 720p encoder and native Freeciv saves. The save also survived reopening the entire supervisor. |
| [Four sessions](integrated-4.json) | Concurrent TLS media, enforced admission and runtime resources, native saves, process failure, revocation and peer continuity. |
| [Dependency qualification](dependency-qualification.json) | Selected package inventory, maintained FFmpeg loopback, Qt SDK tests and offscreen SDL smoke in an isolated Linux container. The workflow artifact also retains the full inventory and installed license texts. |

Verify the retained files with `sha256sum -c SHA256SUMS` in this directory.
Scope is disposable software runners. Test records carry no credentials,
private save contents, physical validation or production support claims.
