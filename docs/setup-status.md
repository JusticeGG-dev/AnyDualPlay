# Verified repository setup

Verification date: 2026-11-28. This report distinguishes live repository setup
from planned product behavior. It contains no private attachment or account data.

## Initial inspection

The target repository returned 404 through the connector and authenticated GitHub
CLI. The organization repository list and a GitHub search returned no AnyDualPlay
repository. The authenticated founder had an active organization administrator
membership. A new public repository was created only after these checks.

## Published foundation

- Repository: https://github.com/JusticeGG-dev/AnyDualPlay
- Default branch: main; status: research / pre-alpha.
- Initial commit: `17b61da0868acba7bc75fada4d01a6fe8e8c39ea`.
- Initial CI: https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46087093299
  completed successfully. Eleven unit tests and repository/link checks passed.
- All requested platform/client directories, English policies, Apache-2.0 license,
  issue/PR templates, architecture, research protocols and benchmark methodology
  are present. No production streaming dependency or platform adapter is bundled.
- Four milestones and thirteen scoped implementation/research issues were created.
  Issue #4 records repository administration validation; #1 remains blocked on PDFs.
- Description and eleven topics identify the project as Linux-first research with
  parallel PS5 feasibility. No compatibility or gameplay result is claimed.

## Access and protection readback

| Resource | Verified configuration |
| --- | --- |
| anydualplay-maintainers | write; only AnyDualPlay repository grant; Bythron only |
| anydualplay-research | triage; only AnyDualPlay repository grant; Bythron only |
| Founder | Bythron retains admin |
| Main checks | foundation from GitHub Actions; up-to-date branch required |
| Pull requests | required; zero mandatory approving reviews |
| Review conversations | must be resolved |
| Force pushes / deletion | disabled |
| Admin enforcement | disabled for founder recovery |
| Pending repository invitations | zero at verification |

Both teams are dedicated to this repository, have no parent team, and were
created without inviting anyone. GitHub included their creator as a member.
Public readers and the organization's existing base read permission remain;
organization-wide permission policy was not modified. Team settings do not
remove organization owners' inherent administration powers.

## Features verified enabled

Issues, Discussions, dependency vulnerability alerts, Dependabot security
updates, private vulnerability reporting, secret scanning, and secret scanning
push protection. Enabling these features is not a completed vulnerability audit
or proof that every secret format will be detected.

## Missing evidence and boundaries

The seven original research PDFs were not recovered. The supplied cached chat
preview has no attachments, no original filenames are known, and the original
thread-reading tool is unavailable in this session. Scoped local workspace and
accessible Drive searches found no originals. No PDF was privacy-reviewed or
published; see issue #1 and research/privacy-review.md.

No Linux/console runtime integration, independent gameplay session, network
transport, real client, or hardware benchmark has been tested. The core model
only exercises local resource-reservation bookkeeping. Product support remains
unproven across all platforms.

No other repository or global organization setting was changed. No person was
invited, no Discord was created, and no firmware, keys, restricted SDK material,
private documents, or credentials were included in published source.

Future changes must recheck the live settings rather than assume this dated
snapshot remains current. The final documentation reconciliation is delivered
through a pull request so the protected-branch workflow is exercised.
