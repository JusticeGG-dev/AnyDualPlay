# Agent instructions

## Scope

Work only in AnyDualPlay and its repository-specific GitHub resources. Never alter
other repositories, organization-wide settings, or unrelated teams. Do not invite
people or create a Discord server without explicit authorization.

## Truth and evidence

- Keep official documentation in English and status at research / pre-alpha.
- Linux is first; PS5 is parallel feasibility research.
- No untested compatibility, performance, independence, or security claims.
- Preserve source provenance; never fabricate missing PDFs or benchmark results.
- Read existing issues, branches, and project policies before making changes.

## Security and dependencies

Never commit secrets, firmware, keys, restricted SDKs, or private logs. Attachments
must pass `research/privacy-review.md`. Review dependency licenses before adding
code; Apache-2.0 applies only where we own or have the required rights.
Read SECURITY.md and docs/dependencies.md. The in-memory session model is not a
sandbox, a host daemon, a streaming implementation, or a hostile-code boundary.

## Validation

Run `python3 -m unittest discover -s tests -v` and
`python3 tests/check_repository.py` after changes. Keep CI least-privileged and
pin third-party actions to reviewed commit IDs. Add meaningful tests for behavior
changes. Report actual checks, untested behavior, and blockers separately.
