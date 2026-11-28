# ADR 0002 — Bounded Linux graphical experiment

Date: 2026-11-28. Status: selected for an experimental CI test only.
Related: issues #5, #6, #7. Production stack remains undecided.

| Candidate | Privilege / devices | Evidence and limitation | Decision |
| --- | --- | --- | --- |
| Separate Xvfb servers | Ordinary user, virtual framebuffer, XTEST, no GPU or physical devices | Real X clients/rendering/input on independent servers; same UID can access files/processes | Selected for reproducible headless proof |
| Xephyr nested servers | Ordinary user plus an existing X display | Visible windows, still shares host display/user boundary | Follow-up physical/interactive validation |
| Separate Wayland compositors | Depends on compositor/backend, DRM and input ownership | Better production candidate, GPU/device and compositor-specific validation needed | Deferred |
| Separate users plus cgroups/systemd scopes | Host administrator/delegation and explicit device policy | Stronger lifecycle/resource boundary; runner privileges would obscure deployment requirements | Next host-enforcement mission |

Selected API contracts: X server `-displayfd` atomically allocates a free display;
`-auth` requires independent MIT-MAGIC-COOKIE-1 secrets; `-nolisten tcp` prevents
TCP X listeners. A local supervisor routes only to its live session environment.
XTEST injects synthetic key events; XGetImage reads actual root-window pixels.
The test checks identity colors, event counters, cross-cookie rejection and
framebuffer separation. It does not infer separation from event logs alone.

The supervisor uses separate process groups, inherited RLIMIT_AS (512 MiB server,
128 MiB app), RLIMIT_CPU (30 seconds cumulative per process), RLIMIT_NOFILE (128),
and disabled core dumps. Admission accounts for 640 MiB and one abstract CPU unit
per session, with no encoder reservation. These are virtual-memory/CPU-time caps,
not aggregate resident-memory limits, CPU scheduling quotas, GPU quotas or a
hostile-code sandbox. No application may be supplied by a remote user.

The parent is a trusted, single-threaded experiment controller. `reap()` must be
polled to detect failures; `stop()` terminates/reaps groups and then releases the
reservation. A parent SIGKILL/reboot does not run cleanup: external service-manager
ownership and restart reconciliation remain blocked on #7. Same-UID processes can
read cookies, signal peers or escape process groups. No network listener, pairing,
remote authentication, encryption, audio, codec or encoder is implemented.
Local revocation means stopping a session and rejecting subsequent routing calls;
it is not proof of remote revocation or encrypted transport.

Public sources (accessed 2026-11-28):
- [X server upstream manual](https://cgit.freedesktop.org/xorg/xserver/tree/man/Xserver.man)
- [X.Org documentation](https://www.x.org/releases/current/doc/index.html)
- [Python process session API](https://docs.python.org/3/library/subprocess.html)
- [Python resource limits](https://docs.python.org/3/library/resource.html)

Acceptance requires ten trials in each direction, unchanged non-target event and
pixel output, denied foreign/missing cookies, failure rollback, continued peer
input after an app crash, and empty reservations/reaped children after teardown.
No latency/performance target is asserted; metrics remain null until #8 defines
and runs a benchmark. Passing this ADR's headless subset does not satisfy M1's
physical hardware, authenticated media transport or full host quota gates.
