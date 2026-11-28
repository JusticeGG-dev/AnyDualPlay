# AnyDualPlay Discord rollout proposal

Date: 2026-11-28. Current status: approved, applied and live-verified. The
original proposal below is preserved as planning history; the execution update
and M004/live-verification records describe the current server.

## Original target proposal — superseded by owner approval

The desktop Discord app is signed in. A relevant existing JusticeGG community is
visible in its server list, but no AnyDualPlay destination was selected or verified.
Only the server list was inspected; no account identifiers, private conversations,
member lists, invitations or screenshots are reproduced here. Plugin discovery
returned no applicable Discord connector; native UI is available as a fallback.

Choose either a dedicated AnyDualPlay server (recommended, clean separation) or
an explicitly named existing server. A dedicated server would introduce exactly
four categories, twelve channels and five ordinary roles as described in
[the blueprint](discord-blueprint.json). Existing-server reuse requires an additive
scope review: no existing channel, role, bot or permission will be overwritten.
Creation, member access and community/security settings await owner approval.
No invitations, public discovery, bot installation or new person assignments are
part of this proposal. No paid feature, boost or subscription is needed.

## Proposed access matrix

| Area | Everyone/member | Maintainer | Moderator | Owner |
| --- | --- | --- | --- | --- |
| welcome/rules/announcements | Read | Post where listed | Post rules/welcome | Full native owner access |
| research/linux-lab/ps5-research/design/help/general/feedback | Read/write | Same plus manage threads | Same plus moderation | Full native owner access |
| team-notes | Hidden | Read/write | Read/write | Full native owner access |
| moderation-log | Hidden | Hidden | Read/write | Full native owner access |

`member` and `researcher` are descriptive labels, not permission escalations.
No ordinary role receives Administrator, Manage Server, Manage Roles, Manage
Webhooks, mass mentions or invite creation. Role creation does not authorize
assigning people. The account owner retains native ownership; no new owner/admin
or automation credential is proposed.

The JSON is a declarative review model, not a Discord API payload. Category and
channel overwrites must be checked in the live UI: deny @everyone View Channel
for TEAM, grant only the named staff roles on each private channel, and explicitly
deny ordinary posting in the three read-only channels. In particular, maintainer
must not inherit visibility of moderation-log from the TEAM category. Test with
Discord's role-view preview before publishing any community content.

## Safety and onboarding

Propose verified-email participation, explicit-media filtering for all members,
moderator 2FA requirement and reviewed native spam/mention safeguards. These are
security settings requiring owner approval at application time. Do not install a
bot to gate access, request passwords or demand console credentials.

Community mode needs designated rules and moderator update destinations and
Discord's current safety prerequisites. Use rules and moderation-log, respectively.
The eight default channels contain five read/write channels, matching the public
onboarding minimum checked on 2026-11-28. Onboarding is optional; do not enable it
just to claim completion if prerequisites or preview fail. Discovery stays off.

## Content and operations

Draft welcome/rules/research/help text is in [messages.md](messages.md); no text
has been sent. GitHub remains the source of engineering issues and decisions.
Discord research should link official evidence and never contain proprietary
firmware, SDKs, cookies, pairing secrets or private research originals. Moderator
notes are not a vulnerability disclosure channel; use the GitHub security route.

Apply in stages: confirm target/owner -> inventory current settings -> create
additive structure -> set/preview least-privilege overwrites -> verify safety
settings -> owner approves/publication scope -> post agreed project information.
Keep a local change record with created objects and prior settings. Rollback is
owner-reviewed reversal of only newly introduced objects/settings; deletion is
never automatic because Discord may not offer recovery. No invitations are issued.

## Live acceptance record (not yet satisfied)

- Confirm exact server and owner authority.
- Read back all twelve channels/five roles and compare with the approved blueprint.
- Preview ordinary user: read-only announcements, five default write channels,
  no TEAM or moderation visibility.
- Preview maintainer: team-notes visible, moderation-log hidden, no elevated server permissions.
- Preview moderator: both staff channels visible and only agreed moderation permissions.
- Verify rules, media/email/2FA safeguards and invitation/discovery/bot exclusions.
- Record sanitized object counts, role-view outcomes and applied-change evidence.

At proposal time, these checks and owner approval were pending. They have since
passed as recorded in the execution update. Offline blueprint validation alone
never proves live Discord permissions.

Official references (accessed 2026-11-28):
- [Discord permission setup](https://support.discord.com/hc/en-us/articles/206029707-Setting-Up-Permissions-FAQ)
- [Community prerequisites](https://support.discord.com/hc/en-us/articles/360047132851-Enabling-Your-Community-Server)
- [Onboarding FAQ](https://support.discord.com/hc/en-us/articles/11074987197975-Community-Onboarding-FAQ)
- [Rules screening](https://support.discord.com/hc/en-us/articles/1500000466882-Rules-Screening-FAQ)

## Execution update — 2026-11-28

The proposal above was approved and applied to a newly created dedicated
AnyDualPlay server. The owner confirmed both guideline acceptances, completed
MFA personally, approved the project identity and authorized the four exact messages.
See [the live mission record](../docs/phase-1/m004-discord.md) and
[sanitized readback](live-verification.json) for passing criteria and limitations.
The initial proposal is retained as planning history, not current live status.

Counting correction: the blueprint's five role entries include built-in @everyone;
four custom roles were created, all unassigned. Twelve text channels were verified.
The default empty voice channel remains private under TEAM instead of being
permanently deleted. Onboarding was not enabled; the planned count check is not
proof of configured onboarding. No active invitations, apps or webhooks exist.
