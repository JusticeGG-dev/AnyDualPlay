# Phase 3 reuse decision — isolated experiment, not production stack selection

Review: 2026-11-29. [Immutable upstream observations](../docs/phase-3/upstreams.json)
record repository HEAD, release, push dates, archival flags and license metadata.
All five observed repositories were unarchived and had recent pushes at review.
That establishes activity, not safety, support guarantees or comparative speed.

| Technology | License / architecture | Decision and performance evidence |
| --- | --- | --- |
| [Sunshine](https://github.com/SunshineStream/Sunshine) | GPL v3 family; host for Moonlight, Linux/software and hardware capture/encode paths | Strong host candidate; multiple viewers of a desktop do not by themselves establish independent workloads. Separate session instances/config/display/audio/device isolation need testing. Not run or benchmarked here. |
| [Moonlight Qt](https://github.com/moonlight-stream/moonlight-qt) | GPL v3 family; mature GameStream client, paired with a compatible host | Reuse candidate for actual desktop clients. Our HTTPS lab adapter is not Moonlight/GameStream compatible. No measured client performance claim. |
| [FFmpeg](https://ffmpeg.org/legal.html) | LGPL base with optional GPL/nonfree build consequences; external CLI supports capture and codecs | Selected for owned PNG → MJPEG and client decode plus private PulseAudio PCM capture. No codec is reimplemented. Startup-per-image deliberately favors reproducibility over low latency; only our measured path may be reported. |
| [GStreamer](https://gstreamer.freedesktop.org/documentation/frequently-asked-questions/licensing.html) | LGPL framework; each plugin/dependency needs its own review | Strong pipeline alternative. [webrtcbin](https://gstreamer.freedesktop.org/documentation/webrtc/index.html) offers media/data with ICE/DTLS integration; more signaling/plugin/runtime setup than this initial deterministic loopback test. No comparative benchmark run. |
| [WebRTC](https://webrtc.org/) / [libwebrtc](https://webrtc.googlesource.com/src/+/refs/heads/main/LICENSE) | Open standards; libwebrtc BSD-style license plus separate third-party terms | Prefer established ICE/DTLS-SRTP/congestion control for future Internet transport over inventing these mechanisms. Signaling, identity, TURN costs and per-session authorization remain application responsibilities. No WebRTC implementation selected or NAT test performed. |
| [Wolf](https://github.com/games-on-whales/wolf) | MIT top-level; GStreamer/Moonlight architecture with isolated virtual desktops/games and container/device requirements | Particularly relevant multi-session reuse candidate. Docker/device/container privilege and GPU integration need independent review and an available host; not installed on the Mac or benchmarked. Top-level MIT does not license all runtime/container content. |

Sunshine's historical URL redirects to SunshineStream/Sunshine at review. The
license texts for Sunshine/Moonlight were read; precise per-file GPL variant and
full transitives remain production-adoption gates, rather than guessing from a
GitHub badge. libwebrtc license blob reviewed: `4c41b7b251e2f7606c70fad48eb92c8a2bc8e357`.
GStreamer and FFmpeg mirror HEADs are research references, not the distro revisions
executed. See [experiment dependency decision](../docs/dependencies.md).

The prototype reuses existing X11 Session/SessionEngine, FFmpeg, PulseAudio,
Python HTTPS/OpenSSL and HTTP multipart framing. Owned glue is limited to local
operator approval, identity-to-session routing, bounded stream requests and
measurement. It does not implement new encryption, codecs, NAT traversal,
GameStream, WebRTC or a production media transport. It binds only 127.0.0.1;
certificate trust is supplied out of band, never bypassed.

[FFmpeg's security page](https://ffmpeg.org/security.html) lists ongoing fixes.
Distro security updates and exact package/build inventory are required; this
review does not certify the installed package set free of vulnerabilities. Only
owned/trusted media is decoded, within time/output bounds on disposable CI. A
public endpoint requires a fresh threat review, adversarial parser/DoS testing,
credential lifecycle, codec/dependency assessment and actual network evidence.

A higher-performance follow-up should compare a persistent FFmpeg/GStreamer
pipeline against an isolated Sunshine/Wolf host with Moonlight on the same
workload/hardware. That comparison is pending; no winner is inferred from project
marketing or differing benchmark configurations.
