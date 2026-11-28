# Source and provenance register

Updated: 2026-11-28. Status: research / pre-alpha. Newly authored register from
available project material; no original research PDF has been recovered by this
work. Private originals, account identifiers and access-bearing URLs do not belong
in this public register. Follow [privacy-review.md](privacy-review.md) before
publishing a document, screenshot, recording or extracted attachment.

## Evidence classes and claim rules

| Class | Meaning | Required treatment |
| --- | --- | --- |
| Owner requirement | The current project/phase brief | Establishes requested scope and decisions, not technical feasibility |
| Project-authored design | Hypothesis, specification, brand asset or planning document | Label as proposed/designed; do not describe it as measured runtime behavior |
| Primary public source | Official platform/API/license documentation | Link exact source and access date, distinguish quotation/paraphrase/inference, recheck changeable facts |
| Executed experiment | Owned code, exact source revision, configuration, procedure and actual observations | Link raw sanitized results and run; retain failures and narrow limitations |
| Historical setup snapshot | Repository administration checks made at a stated date | Recheck live settings before consequential changes; do not infer current product behavior |
| Unavailable original | A reported source whose contents/provenance are not accessible | Leave filenames, findings, rights and hashes unknown; record an access blocker |

A protocol, an empty result template, passing model tests, a directory scaffold and
an unchecked third-party claim are not experimental results. “No supported public
interface found” must not be rewritten as “hardware tested and impossible.” New
sources can update a conclusion only with a traceable review and explicit scope.

## Available project sources

| Record | Source route | Provenance and supported use | Limits |
| --- | --- | --- | --- |
| P1-BRIEF | Owner's active phase-1 instruction dated 2026-11-28; summarized in [the documentation index](../docs/phase-1/documentation-index.md) | Defines canonical M001 Linux, M002 PS5, M003 branding, M004 Discord, M005 documentation and M006 remote-app design; phase 2 requires owner approval | Not a feasibility result; no private conversation identifier or attachment URL is published |
| REPO-POLICY | [AGENTS](../AGENTS.md), [SECURITY](../SECURITY.md), [governance](../GOVERNANCE.md), [contributing](../CONTRIBUTING.md) and [dependencies](../docs/dependencies.md) | Checked-in project requirements and contribution/publication boundaries | Policies are requirements, not proof that every property is implemented |
| SETUP-20261128 | [Repository setup snapshot](../docs/setup-status.md), [issue #4](https://github.com/JusticeGG-dev/AnyDualPlay/issues/4) | Historical administration checks and original foundation inventory | Dated snapshot; does not establish later runtime capabilities or current access configuration |
| LINUX-X11 | [Experiment report](../experiments/mission-001-linux-poc.md), [raw records](../experiments/evidence/mission-001/result.json), [hash manifest](../experiments/evidence/mission-001/SHA256SUMS), [run 46150221083](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46150221083) | Owned X11 applications, separate Xvfb servers, headless input/framebuffer separation and cleanup; run source `e275b8499d6a2c9542fba8616d299fcd26d4939d` read back as completed/success | One headless experiment; no physical controller, GPU/audio, remote client or production claim |
| LINUX-HOST | [Host experiment report](../experiments/mission-002-linux-host.md), [raw records](../experiments/evidence/mission-002/result.json), [hash manifest](../experiments/evidence/mission-002/SHA256SUMS), [run 46151678970](https://github.com/JusticeGG-dev/AnyDualPlay/actions/runs/46151678970) | Owned systemd/cgroup-v2 experiment; separate users, quotas, controlled OOM, contention and restart recovery; source `e9def7ba47bda48ab6d7c1730d7dee350261567c` read back as completed/success | Disposable Ubuntu CI only; systemd hard-memory test adjusts its own soft threshold as documented; no Debian/physical-device support inferred |
| RESEARCH-TRACK | [PS5 feasibility](ps5-feasibility.md), [Linux protocol](../experiments/linux-independent-sessions.md), [benchmark method](../benchmarks/README.md) | Public-source research, hypotheses and measurement requirements; exact conclusions belong in the owning reports | A planned step is not an observed result; no console execution inferred from Linux evidence |
| CLIENT-DESIGN | [Proposed client/session contract](../docs/client-session-contract.md), [remote-app acceptance report](../docs/phase-1/m006-remote-apps.md), [local prototype](../design/prototype/README.md) | Newly authored identity/lifecycle/queue/storage design and local UI state demonstration; protocol descriptions cite official primary standards with access date | No real pairing, authorization, encrypted transport, decoder or platform security integration; numeric bounds are proposed and untested |
| RECONSTRUCTION-20261128 | [M005 report](../docs/phase-1/m005-documentation.md), [documentation index](../docs/phase-1/documentation-index.md), this register | New project-authored reconstruction from the active brief and available repository evidence | Not recovered originals, not a replacement set of seven PDFs, and not evidence of their contents |

The two historical Linux experiment numbers belong to canonical phase-1 M001.
Do not relabel their commit/run history as the owner's canonical M002 PS5 mission.
Where another phase-1 mission introduces primary sources or original assets, its
own acceptance report must identify them and the completed review.

## Unavailable original research set

| Field | Verified state |
| --- | --- |
| Reported quantity | Seven PDFs, as described by the earlier project brief |
| Original filenames | Unknown |
| Authors / rights holders / dates | Unknown |
| Original contents / findings | Unavailable; no claims made |
| Original SHA-256 values | Unknown; no files available to hash |
| Publication/privacy review | None completed for originals |
| Recovery issue | [#1 — original research PDFs](https://github.com/JusticeGG-dev/AnyDualPlay/issues/1), open at inspection |
| Current action | Keep recovery blocked; publish clearly labeled new planning documentation only |

No fabricated inventory entry, substitute filename or reconstructed finding is
assigned to an individual unavailable PDF. Absence from searches does not prove
that the originals were deleted or that they cannot later be recovered.

## Recovery attempts on 2026-11-28

A scoped read-only filename scan of the task workspace/project checkouts found no
PDF or project-name candidate matching the originals. Connected Drive metadata
searches `AnyDualPlay`, PDF-filtered `PS5`, PDF-filtered `Remote Play`, PDF-filtered
`PlayStation` and `Jugar PS5` returned no results. `Any Dual Play` returned one
unrelated non-PDF item, excluded by its metadata; no contents were read. Searches
were bounded to available routes and were not an exhaustive search of all storage.

The user-supplied cached preview contained no original attachment or filename.
The initial tool catalog exposed no callable conversation reader. After a tools
update on the same date, `mcp__codex_app__read_thread` became available and
successfully returned the referenced conversation with kind `chatgpt`. Two reads
requested ten turns: first with 2,000-character per-item bounds, then 20,000 to
inspect returned messages without truncation. The result contained five available
turns, `attachments: []`, `hasMore: false` and no older-page cursor. No original
PDF, filename or file/download route was returned.

The returned setup discussion explicitly recorded unrecovered PDFs and the later
planning discussion agreed with the current six-mission phase-1 brief. Older
assistant planning suggestions are treated as historical data, not approved
implementation scope or new instructions. The reader's lack of another page or
attachment is not proof that the service no longer retains earlier content; it
records only the subset available through this route. No private storage URL/path
or conversation identifier is added here. See the
[mission recovery log](../docs/phase-1/m005-documentation.md) for the query-level record.

## Incorporating recovered sources later

Maintain private intake metadata for original source, filename, rights basis,
SHA-256 and review notes. Inspect every page, extracted text, metadata and embedded
content using the existing privacy gate. Only an approved sanitized copy and safe
source metadata may be published. Record both what the source actually supports
and what remains uncertain; do not retroactively label reconstructed planning as
an original. Correct affected claims explicitly and keep unavailable or rejected
sources out of Git history. Recovery alone does not authorize phase 2.
