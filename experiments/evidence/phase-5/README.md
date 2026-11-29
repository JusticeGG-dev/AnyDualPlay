# Phase 5 source records

Each JSON file is a sanitized output from a standard hosted GitHub Actions
run. The source revision is recorded inside each result. These files contain
observations for the owned Ubuntu software lab. [SHA-256 checksums](SHA256SUMS)
cover the retained JSON bytes.

| File | CI run | Observation |
| --- | --- | --- |
| [multiplay.json](multiplay.json) | [46276492112](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46276492112) | Three and four independent loopback sessions, five-second software streams, simultaneous games and Freeciv match start |
| [systemd.json](systemd.json) | [46276492112](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46276492112) | Four Linux services, pressure recovery, live profiles and targeted cleanup |
| [systemd-repeat.json](systemd-repeat.json) | [46276979040](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46276979040) | Repeated live profile run, including measured pressure deferrals before admission |
| [multiplay-xgalaga.json](multiplay-xgalaga.json) | [46276169209](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46276169209) | Earlier two-second codec replay, XGalaga exit and failed Freeciv client attempt |
| [systemd-pressure-blocked.json](systemd-pressure-blocked.json) | [46275944354](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46275944354) | Sustained I/O pressure prevented the run, with empty reservations |
| [upstreams-first.json](upstreams-first.json) | [46276492112](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46276492112) | Wolf prerequisite observations and first upstream startup attempt |
| [upstreams-pairing.json](upstreams-pairing.json) | [46277214422](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46277214422) | Verified isolated Sunshine TLS API and pairing with Moonlight Qt. Owned pixels remained unverified by the original observer. |
| [upstreams-playback-attempt.json](upstreams-playback-attempt.json) | [46277456755](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46277456755) | Repeated pairing and tried full-window decoded-pixel observation. The expected stream indicators were absent. |
| [upstreams.json](upstreams.json) | [46277743057](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46277743057) | Verified persisted Moonlight trust, application discovery and private Sunshine/Moonlight software H.264 playback |
