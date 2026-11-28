# Phase 1 M003 — Visual identity and branding

Status: **v0.1 design package verified; formal brand adoption pending founder decision**.
Date: 2026-11-28. This is the user's Phase 1 M003, not the next Linux engineering
experiment number. Research / pre-alpha remains the project status.

## Deliverables and provenance

The original [brand package](../../design/brand/README.md) contains five editable
SVG assets: dark/light symbols, dark/light wordmarks and a wide research banner.
The [canonical token file](../../design/brand/tokens.json) defines color, typography,
spacing, focus, control sizes and motion. All shapes are newly authored; no console
or platform-owned marks, external imagery, fonts or icon assets are bundled.
The text wordmarks use a system-font fallback and are not outlined; exact glyph
appearance depends on the viewing operating system.

The identity uses two offset play panes and the name AnyDualPlay. The proposed
line, “Independent sessions. Shared possibilities.” is accompanied by the research
status and a support-evidence link. It is a project objective, not proof of support
for a console, host, client or concurrent workload combination.

## Acceptance and verification

| Criterion | Evidence | State |
| --- | --- | --- |
| Original source symbol and wordmark in light/dark | Five SVG files, parseable XML, viewBoxes, titles/descriptions | Verified |
| Reusable tokens and usage rules | tokens.json and brand README | Verified |
| Readable essential color combinations | Measured sRGB contrast in design/brand/validation.json | Verified for listed pairs |
| Remote product concept applies the identity | Local prototype uses the symbol, tokens and visible research status | Implemented in design preview |
| No unproven support/partnership claims | Asset/UI copy review; explicit research labels | Verified in deliverables |
| Founder chooses and approves final public identity | Requires decision on this reviewable package | Pending |
| Name/trademark clearance and production exports | No register search/legal clearance or full raster/print proof | Not performed |

The v0.1 production of reviewable branding is complete. Formal adoption is not
silently assumed: a founder may accept, revise or reject the package before using
it in an external community, store or release. No existing repository identity,
organization avatar or Discord branding has been changed by these deliverables.

## Limits

Contrast calculations cover the named foreground/background pairs, not every
rendered pixel or all assistive technologies. Small-size raster exports and
cross-platform font metrics remain unverified. No new paid asset, external design
account or font license is required. Visual/browser review results are recorded in
[the design validation record](../../design/VALIDATION.md).
