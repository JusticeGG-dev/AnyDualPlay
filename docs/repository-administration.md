# Repository administration intent

Scope: JusticeGG-dev/AnyDualPlay only. Live GitHub settings are authoritative.

- Public, default branch main, Discussions and Issues enabled when available.
- Dedicated founder-only teams: `anydualplay-maintainers` (write) and
  `anydualplay-research` (triage). No parent team, no unrelated repository grants,
  no invitations, no organization policy changes. Creation may require admin:org.
- Protect main: no force pushes/deletion, require `foundation` CI and resolved
  conversations, no mandatory approving review count for the sole founder,
  admin enforcement off to preserve recovery access.
- Enable vulnerability alerts, private vulnerability reporting, secret scanning,
  and push protection when supported. These features do not prove a clean audit.
- No secrets, external webhooks, deployments, or Discord integration configured.

If permissions or plan availability prevent a setting, record the concrete API
error in the setup report. Do not claim intent as an applied setting. Do not
change global defaults or other repositories to work around a repo-level blocker.
