# AnyDualPlay Phase 1 — Canonical mission and acceptance ledger

Owner brief: 2026-11-28. Project: research / pre-alpha. Work is scoped to AnyDualPlay.
The owner authorized parallel independent phase-1 work and explicitly reserved
phase-2 approval. Never interpret a blocked mission or a negative research result
as permission to start a later implementation phase.

## Canonical numbering and dependencies

| Mission | Canonical scope | Dependency and acceptance source |
| --- | --- | --- |
| M001 | Linux Proof of Concept | [Existing experiment and remaining hardware/media gates](m001-linux.md) |
| M002 | PlayStation 5 research | [Official-source bounded feasibility decision](m002-ps5.md); independent of hardware implementation |
| M003 | Visual identity and branding | [Original assets and design validation](m003-branding.md); formal public adoption is an owner decision |
| M004 | Discord community organization | [Approved target, live permission/settings readback](m004-discord.md); depends on owner access decisions |
| M005 | Documentation recovery OR reconstruction | [Available-source reconstruction and provenance](m005-documentation.md); missing originals stay tracked under #1 |
| M006 | Remote application design | [Desktop/mobile/TV local concept and contract](m006-remote-apps.md); depends on evidence boundaries and M003 identity |

The historical technical reports named “Mission 001” (X11) and “Mission 002”
(systemd host enforcement) both supply canonical **M001** evidence. They are not
renamed, rewritten as PS5 work or discarded. Roadmap M0/M1/M2 are engineering
milestone labels, not this six-mission numbering.

M002 can finish with a supported negative engineering decision; it need not produce
a console implementation. M005 can finish through the owner's explicit reconstruction
alternative; that never turns newly authored text into recovered original research.
M006 is design-only. UI simulation does not satisfy an implementation or transport gate.

## Verification and status rules

[acceptance.json](acceptance.json) is the machine-readable per-criterion record.
A mission is complete only when its declared criteria have passed. Any blocked or
pending mandatory criterion prevents completion. The ledger tests reject a false
complete status and require an explicit authorization record before phase 2. Evidence must identify model/source
checks, actual headless runtime, browser interaction and physical observation separately.

GitHub tracking: [phase-1 ledger #18](https://github.com/JusticeGG-dev/AnyDualPlay/issues/18),
[M001 #6/#7](https://github.com/JusticeGG-dev/AnyDualPlay/issues/6),
[M002 #12](https://github.com/JusticeGG-dev/AnyDualPlay/issues/12),
[M003 #19](https://github.com/JusticeGG-dev/AnyDualPlay/issues/19),
[M004 #17](https://github.com/JusticeGG-dev/AnyDualPlay/issues/17),
[M005 reconstruction #22](https://github.com/JusticeGG-dev/AnyDualPlay/issues/22),
[original recovery #1](https://github.com/JusticeGG-dev/AnyDualPlay/issues/1),
[M006 #20](https://github.com/JusticeGG-dev/AnyDualPlay/issues/20).
Acceptance evidence in branches/PRs is reviewable work, not a merged release.

## Owner decisions and exclusions

The owner explicitly approved a dedicated AnyDualPlay Discord server, its concrete
role/channel/safety proposal and acceptance of Discord's Community Guidelines at
creation time. No invitations, bot installs, new people, spending, hardware changes,
organization-wide grants or unrelated repositories are authorized by this phase.
The owner approved v0.1 identity for this repository and the dedicated Discord;
organization/store identity deployment remains outside that approval.
Sensitive changes require the owner's concrete decision at the relevant action.

The final phase-1 report must list passing deliverables, negative results, incomplete
criteria, exact commits/PRs/checks and unresolved blockers. If mandatory M001 hardware
or other criteria remain blocked, report the phase as incomplete. The owner has
subsequently authorized Phase 2 through [this explicit record](../phase-2/authorization.json),
while retaining M001 partial status and all pending criteria as feature/v0.1 gates.
