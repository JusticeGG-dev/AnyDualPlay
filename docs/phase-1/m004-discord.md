# Phase 1 M004 — Discord community organization

Date: 2026-11-28. Status: **configured and verified in the dedicated AnyDualPlay
server, within the approved scope**. No invitations or additional members.

## Authorization and applied structure

The owner explicitly approved the dedicated destination and concrete proposal,
accepted Discord's creation guidelines and the additional Community Server
Guidelines, approved the v0.1 project icon and authorized the four exact messages.
The owner personally completed the MFA verification needed for the moderator-2FA
setting. No credential/code was requested, recorded or published.

Four categories and twelve text channels were created/read back:

| Category | Text channels |
| --- | --- |
| START HERE | welcome, rules, announcements |
| PROJECT | research, linux-lab, ps5-research, design, help |
| COMMUNITY | general, feedback |
| TEAM | team-notes, moderation-log |

Four new unassigned roles were created: member, researcher, maintainer, moderator.
Together with built-in @everyone this is the five-role blueprint; no separate
owner/admin role is needed because the existing account owns the server. The
initial wording “five ordinary roles” was imprecise: the JSON always specified
four custom roles plus @everyone, and that exact set was applied.

The default empty voice channel was retained under private TEAM, rather than
permanently deleting a Discord object. It is an explicit harmless addition to the
twelve text-channel baseline, hidden from ordinary members and ungranted to the
four custom roles. No unrelated server object was touched.

## Live acceptance observations

Evidence: [sanitized UI verification record](../../community/live-verification.json).
This records actual native Discord readback and built-in role preview, not an API
simulation or the offline blueprint tests alone.

| Criterion | Actual observation | Result |
| --- | --- | --- |
| Approved dedicated destination | AnyDualPlay created; only owner present | Passed |
| Structure and role readback | Four categories, twelve text channels, four custom roles with zero assigned members | Passed |
| Ordinary access | @everyone/member cannot see TEAM channels; general accepts input; welcome/rules are read-only | Passed |
| Maintainer | team-notes visible/writable, moderation-log absent, announcements writable, rules read-only | Passed |
| Moderator | team-notes/moderation-log visible and writable, rules writable, announcements read-only | Passed |
| Dangerous privilege exclusion | @everyone has zero risky permissions; no custom Administrator/Manage Server/Manage Roles/Webhooks/invite permissions | Passed in configured roles |
| Safety | Low/email verification, all-member image filtering, moderator2FA on; community and security updates target private moderation-log | Passed |
| Native moderation review | Existing enabled Block Mention Spam rule read back with20 unique mentions; no custom spam/sanction test sent | Reviewed, bounded |
| Content | Owner-approved exact welcome/rules/research/help messages sent and visible | Passed |
| Exclusions | No active invite links, zero webhooks/apps, only owner, private profile; no discovery enrollment or bot install | Passed |
| Identity | Approved512px icon applied; final Discord screenshot visually inspected | Passed |

@everyone has exactly the four approved base permissions (view channels, read
history, send messages, add reactions). The custom roles add only their listed
thread/message/timeout capabilities. Public start-channel posting is denied at
category level and reallowed only for the exact approved staff/channel combinations.
TEAM visibility is granted per channel, avoiding maintainer inheritance into
moderation-log. The actual role preview confirms this separation.

## Limits and follow-up

No second-account join, live moderation sanction, spam-content injection, destructive
rollback or adversarial audit was performed. Email verification can be bypassed by
assigned roles when onboarding is off, as Discord's own UI warns; no roles or
people were assigned here. Onboarding is optional and was not enabled. Its eight
planned defaults/five writable-channel constraint is an offline design check,
not a claim of configured onboarding. No claim of comprehensive Discord security
is made from these observations.

The approved [blueprint](../../community/discord-blueprint.json) remains a declarative
baseline, not a Discord API payload or credential store. Applied readback is kept
separately. [Rollout history](../../community/discord-rollout.md) preserves the
original proposal and records the execution result. [Exact messages](../../community/messages.md)
contain no secrets or compatibility promises. Server/member IDs, invitations,
account details and private screenshots are excluded from public evidence.

This completes the declared community-organization acceptance subset. Any later
invitation, person/role assignment, bot installation, public discovery, paid feature
or expansion of permissions needs its own owner authorization. Phase2 remains unapproved.
