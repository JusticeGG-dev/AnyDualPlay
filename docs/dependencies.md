# Dependency and licensing gate

No production runtime stack has been selected. Current model/tests use Python's
standard library only. CI's pinned checkout action is listed in THIRD_PARTY_NOTICES.md.

Before inclusion, record for each direct and transitive dependency:

- Exact version or immutable revision and official upstream URL.
- SPDX license identifier, full license/notice obligations, and modifications.
- Compatibility with intended Apache-2.0 distribution, including linking and assets.
- Maintenance/security status, known vulnerabilities, and update owner.
- Codec patent, platform SDK, export, trademark, and redistribution constraints.
- Reviewer decision and date. Uncertain cases remain blocked pending review.

No restricted SDK, proprietary firmware, keys, or unlicensed research artifacts
may be included. “Open source” alone is insufficient evidence of compatibility.
Research references do not become approved dependencies by being linked.
