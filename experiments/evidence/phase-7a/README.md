# Phase 7A measured evidence

The [retained candidate run](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46309108950)
executed the GitHub PR merge tree `b6ee4d4d3cd3d006a496889115be8790919f29ce`
from head `6665e77da8ca95da4e696dff53484ab871df1da0` and main
`795d1a9771f9c0d232674da610b4d976d0bf04e1`. The final candidate returned to
this media path after the comparison below. The records omit credentials
and physical support is outside the test conditions.

| Record | Observed behavior |
| --- | --- |
| [Linux soak](linux-soak.json) | Reference and deadline profiles at 320×200 on the same runner, then two concurrent 640×400 software streams for at least 120 seconds each, interrupted-stream recovery, targeted revocation and cleanup. |
| [Qt and installation](qt-install.json) | Four complete desktop/TV pairs, one using the installed client at 640×400. Each verified media, private audio, ordered input on both epochs and cleanup. The installed host handled two authorized slots and removed its private runtime after SIGTERM. The [native job](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46309108950) also removed the dedicated installation prefix. |
| [Early-video comparison](early-video-trial.json) | The [separate branch revision](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46309385306) sent video before waiting for PCM. The within-run comparison showed no first-frame gain and lower FPS. The final candidate keeps deadline pacing with the original packet ordering. |

Verify the saved records with `sha256sum -c SHA256SUMS` from this directory.
