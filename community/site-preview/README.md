# GitHub Pages website concept

Open [index.html](index.html) from a local checkout, or serve this directory
locally. The page uses the original AnyDualPlay dark icon from
[`design/brand`](../../design/brand/README.md); it is embedded in the HTML so a
single file can be reviewed offline. The layout uses the project's color tokens
and system fonts. All on-page navigation is static.

## Proposed publication path

Once the project owner approves the content, brand placement and launch, copy
`index.html` and `.nojekyll` to the root of a separate public JusticeGG-dev
website repository. Carry the [Apache 2.0 license](../../LICENSE) with the
project-owned assets and source. Set its GitHub Pages publishing source to that
repository's website branch and root folder, then verify HTTPS, links and the
mobile layout at the issued URL. Remove the review label and the
`noindex` tag only after launch approval.

The project repository hosts this review source. A separate website repository
would keep publication and routine site edits independent of the Linux engine.
GitHub Pages can serve this static build from a public repository on GitHub
Free for organizations. The proposal uses the included URL and has no build
dependencies, analytics, forms, runtime services or paid add-ons.
[GitHub Pages publishing sources](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
