# AnyDualPlay visual identity proposal

Phase 1 M003. Original source assets authored 2026-11-28; Apache-2.0 applies to
these project-owned vectors. They are the founder-approved v0.1 project identity for the AnyDualPlay repository and
dedicated Discord server. This is not trademark registration or platform endorsement.

## Idea and use

Two staggered play panes represent separately directed sessions sharing a host.
The offset and two distinguishable tones prevent the mark implying one duplicated
screen. Keep the name spelled **AnyDualPlay**. The short message is **Independent
sessions. Shared possibilities.** Pair public-facing uses with **Research /
pre-alpha** and a precise evidence link; the message expresses the objective,
not a claim that every platform can provide independent sessions.

The assets are `icon-dark.svg`, `icon-light.svg`, `logo-dark.svg`, `logo-light.svg`
and `banner.svg`. All provide a viewBox, accessible title/description, and explicit
colors. Wordmarks keep editable system-font text, so glyph metrics vary by OS;
outlined production wordmarks remain a founder-approved export task. The symbol
is entirely vector geometry and independent of a font.

## Rules

- Prefer the dark mark on a calm dark background and the light mark on white/paper.
- Keep clear space at least the width of a play triangle on every side.
- Minimum suggested icon size: 32 px; use the wordmark at 240 px or wider. Small
  raster exports and print proofs have not been inspected.
- Preserve both pane positions. Do not stretch, rotate, add gradients/shadows or
  place a platform-owned controller/console mark inside the symbol.
- Do not add console support badges, certification claims or a commercial release
  label before platform-specific evidence and approval.
- Color supplements identity: alpha/beta and status always use visible text too.

## Tokens and accessibility

The canonical colors, fallback font family, spacing, control sizes and motion
settings are in `tokens.json`. No external font, icon pack or image is downloaded.
System font use is a runtime fallback, not redistribution of a proprietary font.
Normal essential text uses at least 4.5:1 contrast; large text at least 3:1. The
prototype uses 48 px minimum controls, 3 px focus indicators and reduced-motion
support. `validation.json` records calculated sRGB relative-luminance contrast,
not a certification of a complete assistive-technology audit.

Use ink/paper and white/blue for body/actions. Cyan and violet are decorative or
on night backgrounds; neither is normal body text on white. Use words with warning,
error and success colors. Do not reduce error or focus visibility for branding.

## Approval and provenance

The shapes, layout, text and token choices are newly authored for this project.
No pre-existing JusticeGG logo is represented as licensed to this project. No
trademark register search or legal clearance has been performed. The founder approved v0.1 for this repository and the dedicated Discord server
on 2026-11-28. Store/release or organization-wide identity deployment was not
authorized. The 512 px Discord raster is a visually inspected mechanical export
of icon-dark.svg; its source/hash are in validation.json.
See [M003 acceptance](../../docs/phase-1/m003-branding.md).

Contrast reference: [W3C WCAG 2.2 contrast minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html),
accessed 2026-11-28. The calculated pairs satisfy its 4.5:1 normal-text threshold;
this does not certify the complete product or every proposed screen.
