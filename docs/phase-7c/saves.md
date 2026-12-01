# M016 and v0.1 save evidence review

The [original M016 ledger](../phase-2/acceptance.json) credits owner-scoped atomic
storage, bounded slots, rollback and restart persistence. The
[physical procedure](../phase-7a/hardware-protocol.md) requires two real game
profiles, recognizable in-game state, restart/load, wrong-owner denial and an
interrupted write or replacement recovery.

| Criterion | Reviewed evidence and remaining scope |
| --- | --- |
| Native save format | Phase 7B's Freeciv server produced and reloaded actual compressed saves. The synthetic profiles had distinct owner names and digests. Both recorded turn values were 1. |
| Ownership | The owner-bound store rejected forged and expired-session accesses. Separate game saves were retained and checked. |
| Recovery | After forced graphics process failure, a fresh service restored the saved player and turn. The two-session job also recovered after reopening the supervisor. |
| Interrupted commit | The existing storage tests cover controlled replacement failure. The Phase 7B adapter test rejects a mismatched native payload checksum before committing. These cases protect store integrity. The full campaign needs an interruption during a real, owned interactive game save and verified recovery. |
| Interactive workload | The integrated graphical trial streamed the owned X11 probe. Freeciv ran as a separate server game under the owner service. A continued game with player actions, distinct progress in two interactive profiles and recovery through the physical route are pending. |

M016 remains **partial**. The [v0.1 save criterion](../phase-2/gates.json)
remains pending. The [Phase 7B evidence and checksums](../../experiments/evidence/phase-7b/README.md)
and [exact-head controlled run](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46354942938)
give the scope and revision of the observations.
