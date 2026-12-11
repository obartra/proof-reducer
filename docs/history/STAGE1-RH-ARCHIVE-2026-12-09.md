# RH archive: scoped replay and rebuilt-kernel publication

Report filename follows Os's requested date. Actual block: **2026-12-08
07:46:18–15:46:18 UTC**; heavy work stops at 15:41:18 UTC. Heavy work is stopped and checkpointed. [Stacked PR #17](https://github.com/obartra/proof-reducer-dev/pull/17)
is based on #16 head `e4cb11b2b741eb9fb3e230417e8a131d3aba4421`.
No merge, paid service, hosted CI or internal erase.

## Per-tier savings

Numbers are cumulative against the retained compiled RH baseline, not additive.
Code lines use Stage 1's code-line counter; tokens use LeanLean. Import/header
edits are included in net savings. Compiled records count occurrences, including
helper copies, rather than distinct authored commands.

| Result | Tier | Modules removed | Net code lines | LeanLean tokens | Compiled records removed |
|---|---|---:|---:|---:|---:|
| Accepted | kernel |0|0|0|0|
| Published A002 | rebuilt-kernel |5|236|3,779|45|
| Unfinished A005 retry | projected |71|4,534|74,838|not measured|
| Largest structural A cut | projected |135|10,216|160,279|not measured|

| Whole root-package / Main import scope | Status | Modules | Code lines | LeanLean tokens | Compiled records |
|---|---|---:|---:|---:|---:|
| Retained compiled baseline | baseline replay pending |175,187|15,531,759|237,123,043|1,945,519|
| Published A002 | rebuilt-kernel |175,182|15,531,523|237,119,264|1,945,474|

Frozen proof-owner source accounting is 146,440 modules / 13,454,792 code lines /
205,032,772 tokens. These frozen counters are not a recomputed post-cut proof
cone. The outside-cone source total is 28,747 modules / 2,076,967 lines /
32,090,271 tokens.

### Five-module publication

Publication: `${RUN_VOLUME}/stage1-runs/rh-archive-1209/published/A002`.
Relative alias: `~/stage1-runs/rh-archive-rebuilt-kernel-current`.
Protected workspace remains at
`${RUN_VOLUME}/stage1-runs/rh-archive-1208/candidates/A002/work`.
All six mandatory checks passed: incremental build, exact source/config/link
plan, compiled inventory, fresh stock replay of both rebuilt modules, axiom
audit, exact elaborated target statements and owners. The five targets use
only `propext`, `Classical.choice`, `Quot.sound`.
Targets: `riemannHypothesis`, `riemannZeta_eq_zero_re`,
`LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`,
`LFunction_eq_zero_re_of_isPrimitive`.
Inventory records 45 removed occurrences, 39 canonical disappearances and 0
owner moves; the 5 rebuilt own records are unchanged.

The publication explicitly records `tier=rebuilt-kernel`, `accepted=false`,
`baseline_replay_pending=true`, `full_gate_passed=false`. Its initial refreshed
coverage was 1,871 reused +2 fresh / 146,441 required, 144,568 missing, zero
mismatches. Final coverage is refreshed at closeout; the baseline is still
incomplete. No number in the rebuilt-kernel row is claimed as accepted.

## Gate policy and automatic upgrade

[Gate specification](STAGE1-ARCHIVE-GATE.md): for proof-owner cone C, removed
modules D and candidate rebuilt modules B, require `(C ∪ B) − D`. Every rebuilt
module requires fresh stock receipts bound to candidate compiled SHA-256.
Unchanged required modules reuse hash-verified baseline receipts; removed
modules and unchanged modules outside C need none. Old outside-cone receipts
are preserved. The required baseline owner set is 146,440, not 175,187.

A successful Main replay checks Main's own constants against its imported
environment; it does not replace separate receipts for imported modules.
Stock kernel replay, the axiom allowlist and exact statement/owner comparison
are unchanged. Exact source-plan inventory still blocks unplanned source
changes. Compiler-generated changes are provenance events, not gate blockers.

The coordinator tests registered publications every 60 seconds while it owns the
heavy lock. Once every unchanged required baseline receipt exists, it
revalidates source/inventory/rebuilt receipts/target audits and appends an
immutable upgrade event to kernel/accepted. A mismatch blocks publication;
a deadline/resource stop defers upgrade. Resuming retries it. Published
workspaces are protected immediately, including while baseline replay is pending.

## Class A whole components

| Classification | Components | Modules | Payload code lines | LeanLean tokens |
|---|---:|---:|---:|---:|
| All A |1,810|20,405|1,509,717|23,497,628|
| Structurally eligible components |48|135|10,209|160,279|
| Held by surviving source importers |1,762|20,270|1,499,508|23,337,349|

Grouping adds **0 modules** beyond the previous 135: the earlier executable-A
calculation already found the greatest joint deletion fixpoint. Deletion
obligations run toward importers. Most A dependencies lead to retained
outside-cone B source modules, so A membership alone does not permit deleting
them. Each held module has a retained-source-importer witness. Eligible
components are formed within the maximum cut and satisfy the requested rule:
every surviving external importer is a pure aggregator.

An independent reverse-topological boolean recurrence checked all 175,187 roots
and the partition of all 20,405 A modules (1.850 s). Component classification took
2.518 s. Direct source counters matched all 135 largest-cut modules and all 72
initial bounded-trial modules. The full component ledger and input hashes are
retained on the drive; curated evidence binds them by SHA-256.

### Largest emission and bounded retry

The 135-module cut edits 9 aggregators, forcing 43,064 root rebuilds, 33,338in-cone.
It was emitted as A003-largest using a verified APFS clone of 1,016,518 entries /
108,956,133,509 logical bytes in 407.64 s. Its initial flat-rate gate estimate was
416.02 h, so no build was admitted. That estimate also omits import-context
heterogeneity and must not be used as an upper bound. Emission is projected,
not a passed gate. Its workspace was cleaned before the next attempt; records
are retained.

The fallback A004 selected 25 components / 72 modules / 93 rebuilds, initially
projected 4.54 h. After one aggregator built, surviving source command
`Formalism.MainNotions.Wire.t7` failed at
`LogXLowerFamilyOfTheorems.lean:31:2` with
`error(lean.unknownIdentifier): Unknown identifier kernel_ratio_closed_of_class`.
Owner module:
`Formalism.SharpRestriction.GlobalSchurBounds.GlobalRankLatticeProofs.UnitTraceSumBounds.KernelRatioClosedWithCharacters`.
Both source declarations are outside the frozen declaration frontier; the
referrer's module survives under the whole-module rule. Restored that whole
one-module component (8 payload lines / 67 tokens). Authenticated .ilean source
references across all 93 rebuild modules find exactly this component with an
authored-name use. This was an elaboration dependency, not a kernel or statement
failure; neither check had started. Failed workspace cleaned, all records kept.

A005 removes 24 components / 71 modules, including the published five. The restored
LogX module passes. **81/93 source rebuilds are checkpointed**, totaling
2,415.009 completed compiler seconds. Twelve pending modules each have
90,682–186,200 modules in their import contexts. The initial ordinary-module
average underestimated them. Context-scaled whole-root measurements project
23,562.328 seconds remaining source build +45,151.918 seconds fresh replay of
all 93 +4,600 seconds reserve =73,314.246 seconds (20.37 h). This is an
extrapolation, not a measured duration or a proven upper/lower bound.

Time re-admission refused the remaining block. This coordinator sent a recorded
SIGTERM at 10:26:36.988 UTC; the owned job stopped at 10:26:37.647 UTC, preserving
81 completed build checkpoints. Interrupted job wall time 3,164.858 s, peak RSS
20,886,962,176 bytes. The unfinished workspace is retained to resume the same
attempt; no successor candidate was started. No kernel replay or target audit
started for A005, so its saving stays projected. Baseline replay resumed after
verifying the foreground parent exited and the shared heavy lock was free.

A private-name source-map issue was corrected before the retry: .ilean text
encodes a numeric private discriminator. Both raw and typed interpretations
now protect authored private names, including helper-looking `foo.eq_1`.
A regression rejects its unplanned disappearance; actual compiled private names
validate the mapping. No published result used the faulty classification.

## Measured candidate work in this block

| Attempt | Compiler invocations | Completed source builds | Compiler failures | Planned interruptions | Attempt wall seconds | Peak RSS bytes |
|---|---:|---:|---:|---:|---:|---:|
|A003-largest|0|0|0|0|422.887|412,008,448|
|A004-bounded|2|1|1|0|468.243|7,099,056,128|
|A005-source-restored|82|81|0|1|3,164.858|20,886,962,176|

These are archive candidate builds, excluding fixture compilers. A002's prior
build/replay/axiom/statement receipts were revalidated for publication; they
were not rerun or counted as new builds. No retained baseline was rebuilt.
The A004 failing compiler ran 15.103 seconds. A005's interrupted in-flight
module has no completed-build receipt and is retried when this attempt resumes.

## Parallel baseline replay

| Workers | New completed modules | Wall seconds/module | Peak owned RSS bytes |
|---:|---:|---:|---:|
|1|32|13.519935|7,072,694,272|
|2|64|7.529184|13,937,737,728|
|3|96|5.390506|20,170,194,944|
|4|128|4.267434|25,537,576,960|

These are successive, unpaired samples. Chosen settings: 4 workers, 7.25 GiB
reservation each, 30 GiB aggregate throttle / 32 GiB stop / 36 GiB hard RSS limit.
The original 9 GiB reservation admitted only 3; measured 4-worker memory justified
the smaller reserve. A throttle preserves completed prefixes, lowers concurrency
and requeues only unfinished names. A single worker over the memory budget
stops instead of retrying indefinitely. Unexplained worker exits fail the job.

One coordinator writes the retained SQLite checkpoint. Workers use the pinned
stock checker with hash-bound source/compiled inputs and sidecar completed
markers. Setting workers=0 drains at chunk boundaries and releases the shared
heavy lock. Foreground builds/audits pause replay under the one-heavy-job rule.
All long jobs run under caffeinate. Missing/remounted/wrong-owner drive, free
floor, RSS or calendar checks stop work without an internal fallback.

Current progress: `~/stage1-runs/rh-archive-replay-current/progress.json` and
`rh-archive-1207/checkpoints/kernel/current-progress.json`. The old
`kernel/progress.json` is a prior-block snapshot, not current progress.
The authoritative database remains
`rh-archive-1207/checkpoints/kernel/kernel.sqlite3`.

The four-worker pilot projected 7.14uninterrupted active days; its conditional
finish from 08:40 UTC was 2026-12-15 12:02 UTC. Production rate, remaining active
hours and a new conditional finish are recorded at closeout. These projections
exclude foreground pauses, larger later contexts, memory backoff and downtime
between authorized blocks. The actual job stops this block at 15:41:18 UTC.

## Class B plan — projected only

All 8,342 B modules are ranked by fan-out after the proposed A005 cut; first 10
groups cover 811 modules, 7,531remain ranked/unbatched. The plan is conditional
on A005 passing, not a deletion-safety claim. Surviving non-aggregator source
references and registration effects still require a gate.

| Batch | Modules proposed | Rebuilt roots | Initial flat estimate, hours | Context projection, hours |
|---:|---:|---:|---:|---:|
|1|100|60|3.064|24.660|
|2|100|204|5.604|55.797|
|3|100|245|5.996|66.407|
|4|100|88|4.493|30.297|
|5|75|294|6.466|73.168|
|6|97|300|6.523|70.820|
|7|61|300|6.523|72.868|
|8|78|299|6.513|83.877|
|9|56|299|6.513|76.144|
|10|44|300|6.523|76.436|

The initial flat estimate for batch 1 was 3.064 h;44 of its 100 modules have
registration flags. Revised context projections supersede flat estimates for
admission. They use max(ordinary-module floor, prior whole-root rate ×
transitive import count), plus 4,600 s audit/copy/inventory/finalization reserve.
They are planning extrapolations, not measured durations or proven bounds.
All groups exceed the remaining block, so no B build starts. The context pass
used 800,473,088 bytes peak RSS / 6.458 s and independently matched all pending
A005 context counts. Full ledgers remain on the drive, SHA-bound in
[context evidence](../evidence/rh-archive-2026-12-09/context-cost-estimates.json).

## Local checks; hosted CI disabled

| Local check | Result | Wall seconds | Peak RSS bytes |
|---|---|---:|---:|
|Planner|179 pass, 6 native-only skips separately exercised|1.439process / 1.286 tests|—|
|New tier/parallel/inventory native suite|15/15 pass|7.751|—|
|Lean 4.35.0 kernel/native|12/12 pass|406.951|3,609,657,344|
|Lean 4.34.1 kernel/native|12/12 pass|467.359|3,636,051,968|
|Lean 4.33.1 kernel/native|5/5 pass|267.328|3,564,830,720|

Fixtures include actual concurrent stock workers, pause/drain/shared-lock
release, hash-bound restart/idempotence, combined replay tamper rejection,
source-vs-generated inventory, private source numerals, source-reference
component restores, memory backoff and publication input-overlap guards.

Pure tests alone unset production external-policy variables because they mock
internal low-space values; TMP remains external. An initial inherited-policy
run raised 5expected stronger external-stop exceptions and was retained in the
logs. Real writes/native jobs always kept the external guard. All 6 native-only
planner skips were separately exercised. The private-name Python fix was
followed by the final planner/native suite; kernel/adapter/Native algorithms are
unchanged from the passed pin matrix.

The sole hosted workflow remains `workflow_dispatch` only and
`disabled_manually` (workflow 436500140). Zero dispatches, re-enables or hosted
minutes. Linux full-tier/Comparator execution is not claimed. Source/receipt
hashes: [evidence index](../evidence/rh-archive-2026-12-09/sha256.json).

Exact [local check commands](../evidence/rh-archive-2026-12-09/local-check-commands.sh)
and planner/native receipts are retained. Reproduce the planner
with the argv in `rh-archive-1209/checkpoints/planner-final-v5.json`.
Kernel/native matrix uses `python3.13 -B -m unittest -v
stage 1.fixture.IntegrationFixtures` on 4.35.0and4.34.1, then
`stage 1.test_archive.ArchiveNativeFixtures
stage 1.test_archive_cut.ArchiveCutNativeFixtures` on 4.33.1.
Final tier suite: `python3.13 -B -m unittest -v stage1.test_archive_tiers` with
`STAGE1_TEST_ARCHIVE_NATIVE=1`; use the recorded toolchain/environment and drive TMP.
No baseline project rebuild is part of these fixtures.

## Resources and erases

Start free space: internal 176,693,714,944 bytes; external 353,420,210,176 bytes.
Hard floors 15 GB internal / 60 GB external, each retaining the existing 11 GB stop
reserve. Foreground stop RSS 30 GiB leaves room for the paused coordinator.
APFS allocated sizes are not a usage cap. Final free/minima/peak follow at closeout.

Only these stopped, unpublished tool-generated workspaces were erased, after
checking no current/published result points into them. All records, receipts,
setup records, logs, provenance and evidence remain; baselines, caches and
published workspaces were preserved. No internal erase.

| Exact erased workspace under rh-archive-1209/candidates | External free before | External free after | Real external gain |
|---|---:|---:|---:|
|A003-largest/work|351,644,143,616|352,012,812,288|368,668,672|
|A004-bounded/work|349,664,186,368|350,009,991,168|345,804,800|

Combined measured external gain 714,473,472 bytes. Internal free concurrently
changed−158,441,472 and+137,715,712 bytes respectively; those were host
fluctuations, not internal erases. A005 is an unfinished retained checkpoint.

## Pins and resume

Lean 4.33.1commit `819816b2e0a3bf405af45ae5c7af2491d8f5bee6`;
Mathlib `0df444a360eaa60ab8c11dca51a86af692955474`;
stock LeanChecker SHA-256
`eb5dee411837629f09c5c18d63cc833d30335a46048bc586642742e90aa65d5f`;
frozen owner cone SHA-256
`96e8d55965e3658a89fa4c262a577141c30d70f79c0e5fa26d1784cefde7bfde`.
All package inputs and the frozen runtimes remain on the SanDisk. Per-file
runtime manifests and immutable launch receipts identify each epoch.

Resume baseline replay in a newly authorized block with an explicit UTC deadline
61 seconds to 8 hours ahead. For a block beginning 2026-12-09 07:46 UTC:

```sh
${RUN_VOLUME}/stage1-runs/rh-archive-1209/resume-baseline.sh 2026-12-09T15:41:18Z
```

Add `--check` for a no-launch preflight. The launcher verifies all frozen runtime
files, drive guards and absence of an existing owned job/heavy lock. Its live
preflight correctly refused a second coordinator. It runs under nohup/caffeinate,
resumes the same scoped SQLite/prefix checkpoint, and never starts a project
build. The deadline must be adjusted for the actual newly authorized block;
nothing is scheduled automatically after this block.

To resume the same unfinished candidate, first drain/stop baseline replay and
set `replay-control.json` workers to 0 (preserving publications). Verify no owned
compiler/replay worker remains. Source `resume-env.sh`, which selects runtime-v5;
then for the same next-day block:

```sh
source ${RUN_VOLUME}/stage1-runs/rh-archive-1209/resume-env.sh
/usr/bin/nohup /usr/bin/caffeinate -dimsu /opt/homebrew/bin/python3.13 -B \
 ${RUN_VOLUME}/stage1-runs/rh-archive-1209/run-component-candidate.py \
 --candidate A005-source-restored \
 --cohort ${RUN_VOLUME}/stage1-runs/rh-archive-1209/components/source-restored-cohort.json \
 --until-utc 2026-12-09T15:41:18Z --build-until-utc 2026-12-09T12:51:18Z \
 > ${RUN_VOLUME}/stage1-runs/rh-archive-1209/logs/candidate-A005-resume-$(date -u +%Y%m%dT%H%M%SZ)-$$.log 2>&1 &
```

This validates/skips completed compiled outputs and resumes the same source
plan; no new baseline build. The separate build cutoff reserves 10,200 seconds
before the heavy deadline. Rebuilt stock replay is chunk-checkpointed; all gates
must finish before publication. A005 may require multiple blocks. Never erase
this unfinished workspace unless it is superseded/rejected, and preserve its
records if applying the standing cleanup rule before a successor attempt.

## Closeout

Baseline replay stopped at the calendar cutoff, with 5,763/146,440
required owner modules checked, 4,212 new this block
(320 pilot +3,892 production), 140,677 remaining.
The global-root database has 5,953 receipts including
190 outside-cone receipts retained from prior work. There were no kernel replay
failures or RSS throttle events. Stop reason: `archive wall-clock deadline exhausted`. All owned heavy
workers/coordinator/caffeinate processes exited; the heavy lock is available.
No work is scheduled beyond this block.
The final stop committed 13 completed modules from each of four in-flight
chunks (52 total), with immutable interrupted-prefix receipts retained.
The stopped-job resume preflight confirms no owned job and a free heavy lock.

Four-worker production active wall 18,871.447 s /
3,892 completed modules =4.848779 s/module. Remaining equivalent
active time 189.475 h. Conditional uninterrupted
finish from the stopped checkpoint: **2026-12-16T13:09:49.233409+00:00**. This is not a
scheduled finish and excludes downtime, foreground pauses, larger contexts and
memory backoff. At most 8 h/day would require about
23.68 additional full replay-only blocks.

Publication coverage refresh passed
in 79.093 s. A002 remains **rebuilt-kernel**,
with 5,763 reused +2 fresh /
146,441 required, 140,676 missing,
0 mismatches. Accepted savings remain 0. This refresh
revalidated the existing passed components; it did not build or replay a project.
No kernel or exact-statement failure occurred in this block.

| Resource, bytes | Internal | External |
|---|---:|---:|
|Before block|176,693,714,944|353,420,210,176|
|After verification|166,826,074,112|346,280,456,192|
|Minimum sampled by guards|166,826,074,112|346,229,252,096|

Peak owned heavy-job RSS **25.409 GiB**
(27,282,964,480 bytes), below 36 GiB. No floor breach.
No internal erase. The two permitted external scratch erases recovered
714,473,472 bytes in measured host free-space changes. A005 remains 81/93
unfinished source rebuilds with its workspace and all records retained.
All code checks remain passed; hosted CI remains manual-only/disabled.
Code reproduction revision `187a2ff`; subsequent PR commits update this report
and evidence. [Final resource/stop receipt](../evidence/rh-archive-2026-12-09/final-resources.json).
