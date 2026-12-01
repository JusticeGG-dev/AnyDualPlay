# AnyDualPlay website proposal

Open [index.html](index.html) locally to review the static English site. It uses
the [approved AnyDualPlay identity](../../design/brand/README.md), system fonts
and the embedded dark icon. The page links to the integrated Linux evidence,
physical test gaps, and [the volunteer discussion](https://github.com/JusticeGG-dev/AnyDualPlay/discussions/65).

## Proposed GitHub Pages configuration

| Setting | Proposal |
| --- | --- |
| Repository | Dedicated public project site, proposed `JusticeGG-dev/anydualplay-site` |
| Publishing source | Deploy from a branch, `main` and `/` in the dedicated site repository |
| Expected URL | `https://justicegg-dev.github.io/anydualplay-site/`, subject to repository name availability and organization policy |
| Expected cost | €0 on GitHub Free for organizations, using the included domain |
| Site contents | `index.html`, `.nojekyll`, `LICENSE`, `NOTICE` from this project |
| Data collection | The site serves static files. Volunteer replies use GitHub Discussions. |

Enable Pages only after the owner approves the deployment, repository name and
site branding. On the approved publishing copy, remove the review label and
`noindex` tag. Check HTTPS, keyboard focus, mobile navigation, the Discussion
link and the evidence links at the issued URL. Confirm that the approved icon
and color tokens match the source and that publishing contains only site files.
Retain the exact source revision for rollback; revert the dedicated site commit
if it needs correction.

[Publishing source documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
