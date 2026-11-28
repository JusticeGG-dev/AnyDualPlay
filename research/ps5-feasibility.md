# PS5 feasibility — Phase 1 M002

Status: desk research completed with a bounded **NO-GO** decision for two
independent PS5-hosted workloads through the public consumer interfaces reviewed.
No PS5 integration, hardware experiment or compatibility claim is established.
Review date: 2026-11-28. Related issue: #12.

## Target and decision

The target is one physical PS5 running two distinct applications/games at the
same time, each with its own authorized input and audiovisual output route.
Mirroring a screen, sharing control of one game, split-screen multiplayer and
streaming a second game from Sony's cloud are different capabilities.

**Decision:** do not implement a PS5 multi-session host in this phase. The reviewed
public interfaces expose remote control/sharing of an existing console session,
not creation of independent host workloads or allocation of per-workload media
and input. This is an engineering gate based on available documented interfaces,
not a hardware proof of impossibility or a claim that no private platform API
exists. A documented supported interface meeting the target is required to reopen
this decision. Third-party claims alone do not supply that evidence or permission.

## Official evidence ledger

All sources below were opened on 2026-11-28. They describe consumer products,
not AnyDualPlay support. No source code, screenshots or game assets are copied.

| ID | Official source | Documented observation | Implication for this target |
| --- | --- | --- | --- |
| S1 | [PS Remote Play guide and restrictions](https://remoteplay.dl.playstation.net/remoteplay/lang/en/index.html) | Lists official client routes for Windows, Mac, mobile, Android TV, another PS5/PS4 and Portal. It describes remote console control. | A consumer client inventory is not a multi-session host API. |
| S2 | [Remote Play on PC and Mac](https://www.playstation.com/en-us/support/games/playstation-remote-play-on-pc-and-mac/) | Sign in with the console account; the connected console's screen appears on the computer. Pairing can require the same network and an on-console code. | Documented route is to the console's screen, not a new independently allocated workload. |
| S3 | [Control a PS5 from a Mac](https://remoteplay.dl.playstation.net/remoteplay/lang/en/1100002.html) | Uses the official app, console account and compatible controller. The download requires accepting SIE's application agreement and privacy policy. | Consumer use documentation does not establish a grant to embed, redistribute or reimplement Sony software/protocols. No such grant is claimed. |
| S4 | [Control a PS5 from another PS5](https://remoteplay.dl.playstation.net/remoteplay/lang/en/1100004.html) | Host/client use the same account. Added players can join one multiplayer session; the initiator quitting ends it for the other players. | Added players are not separate application workloads. This guide does not establish a universal number of simultaneous remote clients. |
| S5 | [PS5 Share Play](https://www.playstation.com/en-us/support/games/ps5-share-play/) | A visitor views/controls or joins the host's game. One visitor at a time; the visitor's own game is suspended. Sessions expire after one hour. | Sharing one game does not meet workload independence. |
| S6 | [Portal cloud-streaming requirements](https://www.playstation.com/en-us/support/subscriptions/psportal-cloud-game-streaming/) | Cloud streaming requires Portal, an eligible adult account, Premium membership, a supported region and eligible games. | A separately hosted paid service is outside a single-PS5 host experiment. No purchase is proposed. |
| S7 | [Official cloud-streaming announcement, 2025-11-05](https://blog.playstation.com/?p=411518) | Sony distinguishes cloud streaming from Remote Play and describes playing from the cloud while a PS5 is off or used by a different account. | Concurrent console/cloud play does not prove that the console runs both workloads. |
| S8 | [Portal product FAQ](https://www.playstation.com/en-us/accessories/playstation-portal-remote-player/) | Remote Play does not itself require Plus; a game's online multiplayer may. The cloud feature is presented separately. | Do not conflate Remote Play, online multiplayer and cloud-subscription requirements. |

## Account, input and concurrency boundaries

The per-user Remote Play enable setting and another user logging into the console
are documented in [S2](https://www.playstation.com/en-us/support/games/playstation-remote-play-on-pc-and-mac/).
Those UI/account facts do not establish separate concurrently executing games.
[S4](https://remoteplay.dl.playstation.net/remoteplay/lang/en/1100004.html) describes
added-player controllers inside the same multiplayer session and notes a microphone
restriction in that mode. Do not infer an exact universal Remote Play connection
limit from reports about a particular client, firmware or account combination.

[S1](https://remoteplay.dl.playstation.net/remoteplay/lang/en/index.html) excludes
some games/peripheral-dependent titles and prevents Remote Play from being used
with Share Play, console cloud-game streaming, disc/video/music playback and
certain VR functions. Some scenes can be unavailable. Controller features can
also be limited. These restrictions concern the official app and may change.

For [Share Play](https://www.playstation.com/en-us/support/games/ps5-share-play/),
the host needs Plus; playing together requires it for both participants. Region,
age and parental controls may restrict access. Remote Play is unavailable while
Share Play is active. These are shared-session restrictions, not isolation APIs.

## Platform/version and evidence limits

The version-specific [Remote Play index](https://remoteplay.dl.playstation.net/remoteplay/lang/en/index.html)
reports Windows/Mac app version 9.5.0 and removal of Big Sur support on Mac.
The [generic PC/Mac support page](https://www.playstation.com/en-us/support/games/playstation-remote-play-on-pc-and-mac/)
still lists Big Sur, whereas the [Mac-specific guide](https://remoteplay.dl.playstation.net/remoteplay/lang/en/1100002.html)
starts at Monterey. This inconsistency is recorded, not silently resolved as a
verified support claim. The latter guide describes USB/Bluetooth options and
feature-dependent controller behavior; no combination was tested here.

No console model, firmware revision, app build installed locally, game version,
account entitlement, controller firmware, network performance or runtime result
was measured. The guides require current system software but do not fix one
firmware build for this study. Therefore hardware configuration and runtime
measurements are **unavailable**, not assumed current or reported as zero.

## Optional future verification — not executed

A future separately authorized experiment could use only the official app and
supported controls on an owned console: record exact builds and game licenses;
observe the remote and local screen; perform harmless distinguishable actions;
try only ordinary supported account/game switching; record whether remote/local
activity affects the same workload; disconnect and restore initial settings.
Do not buy devices/subscriptions, change firmware, add accounts, accept new terms,
pair devices or alter console settings under this report's desk-research scope.
Private identifiers, pairing codes, images and audio would require review before
publication. No packet extraction, proprietary material or circumvention is needed.

## Acceptance and reopening gate

| Desk-research criterion | Result |
| --- | --- |
| Current primary public sources and access dates | Pass: official ledger above |
| Remote display versus independent host workloads distinguished | Pass: target and interface comparison |
| Account, controller and concurrency restrictions captured without inventing a cap | Pass: documented boundaries and uncertainties above |
| Evidence-backed go/no-go with precise scope | Pass: NO-GO for implementing the target through the reviewed public interfaces |
| No firmware, keys, restricted SDK material or bypass instructions | Pass: sources and outputs are public-documentation summaries only |
| Hardware validation | Not executed; requires an authorized console and separate safe protocol |

A future GO requires an identified officially supported interface, a demonstrated
rights/access basis and authorized hardware observations of two independent
workloads with separately controlled media/input. Until then keep PS5-host support
unproven. A single-session consumer Remote Play study may be scoped separately;
it must not be sold as satisfying AnyDualPlay's independence contract.
