# Third-party notices

The initial source model and tests use only Python's standard library; no vendored
third-party runtime libraries, codecs, firmware, SDKs, or research PDFs are included.
Python and GitHub Actions are external development/runtime services, not relicensed
by this repository. CI uses the official `actions/checkout` action under its own
MIT license, pinned to an immutable revision; see its upstream LICENSE.

| Item | Use | License / review |
| --- | --- | --- |
| Python 3.11+ | Reference model and tests | Python Software Foundation license; not redistributed |
| actions/checkout | CI checkout | MIT; pinned v4 revision in workflow |
| GitHub-hosted Ubuntu runner | CI execution environment | Service and bundled tools have their own terms |

No third-party dependency has been approved for a production streaming stack.
Before adding one, record its exact version, upstream source, license, notices,
transitive dependencies, vulnerability review, redistribution restrictions, and
codec/patent considerations in `docs/dependencies.md`. Do not copy implementation
code from research links without checking its license.

PlayStation, PS4, PS5, Xbox, SteamOS, Windows, macOS, and other product names belong
to their respective owners. Mentioning a platform implies no affiliation,
endorsement, certification, or demonstrated compatibility.

Mission 001 uses external Ubuntu X.Org packages (Xvfb, xauth, X11 and XTEST
libraries) for headless tests and the official MIT-licensed upload-artifact
helper pinned in CI. No third-party code/assets are copied into the repository.
See docs/dependencies.md and the run artifact's installed-package copyright
records for component-level scope. The owned C probe remains Apache-2.0.

Mission 002 calls Ubuntu's external systemd service manager for disposable-host
tests. Its LGPL-2.1-or-later core and component-specific notices remain applicable;
no systemd code is linked, copied or redistributed here. Exact tested systemd and
runtime package revisions are retained with the Mission 002 evidence inventory.

Phase 3 calls external distro FFmpeg and PulseAudio tools. The executed FFmpeg
build enables GPL components; its original license/build/component obligations
remain applicable. PulseAudio and its modules retain their own LGPL/component
notices. External XBill/XGalaga games retain GPL-2.0-or-later and their bundled
component licenses. No tool binary, source, game asset or game image is redistributed
here. Exact versions/build flags and full artifact notices are referenced in
`docs/dependencies.md` and `docs/phase-3/report.md`. No production stack approval
or codec/patent clearance is implied; Apache-2.0 covers only owned project code.

Phase 4 uses external Qt 6 (applicable LGPLv3/GPL/commercial and third-party module
terms), SDL2 (Zlib), CMake/Ninja and aqtinstall (MIT build installer). Qt/SDL retain
their own licenses; no Qt binary, Moonlight GPL code or third-party game asset is
committed or relicensed. The optional SDL2 archive is hash-pinned and unmodified.
CI artifact notices and exact executed versions, build/relinking scope and future
redistribution gates are linked from docs/dependencies.md and the Phase 4 report.
