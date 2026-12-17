# RH archive module pass, 2026-12-08

**Accepted savings: 0.** The five-module candidate passed its build, fresh stock replay of rebuilt modules, exact source/inventory checks, axiom audits and exact target statement comparison. The complete gate is blocked on unchanged-module replay coverage; the candidate is unpublished.

Coverage at the latest candidate check: 1,741 unchanged receipts reused + 2 fresh rebuilt-module receipts / 175,182 retained root modules; 173,439 missing, 0 mismatches. Original baseline replay is checkpointed at 1,741/175,187 and stopped at the scheduled 07:09 UTC deadline. The final completed five-module prefix is committed; no owned Lean worker remains.

Block: 2026-12-07 23:14–2026-12-08 07:14 UTC (00:14–08:14 CET), heavy stop 07:09 UTC. Branch `dev/stage1-rh-module-pass`, [draft PR #16](https://github.com/obartra/proof-reducer-dev/pull/16), stacked on #15 head `8ed7776fc7f1a356f855058ac9bc6b0fb46f3e8f`. No merge, hosted Actions run, paid service, internal erase or unrelated-branch change.

## Measured classification; projected cuts

Root-package sources only. Import closure and whole package originally coincide. The frozen proof-owner cone is an accounting input, not a removable import slice. Code lines and tokens use the existing LeanLean counter.

| Input scope/class | Modules | Code lines | LeanLean tokens |
|---|---:|---:|---:|
| Whole package / import closure | 175,187 | 15,531,759 | 237,123,043 |
| Frozen proof-owner cone | 146,440 | 13,454,792 | 205,032,772 |
| Outside proof-owner cone | 28,747 | 2,076,967 | 32,090,271 |
| A: no direct non-aggregator in-cone importer | 20,405 | 1,509,717 | 23,497,628 |
| B: direct non-aggregator in-cone importer | 8,342 | 567,250 | 8,592,643 |
| A held by surviving source-module dependencies | 20,270 | 1,499,508 | 23,337,349 |
| A executable with aggregator-only edits | 135 | 10,209 | 160,279 |

There are 150 strict pure aggregators: zero compiled records and source containing only imports/comments/whitespace. A/B is a direct-import classification. Surviving non-aggregators protect 20,270 A dependencies; removing them would require source-module import edits beyond this A pass. The executable fixpoint leaves 135 A modules. Its payload totals above exclude future aggregator-header expansion.

All 135 would edit nine aggregators and rebuild 43,064 root modules, including 33,338 in-cone modules. The historical source-build projection is 861,479 s (239.3 h), outside this block. A bounded five-module / two-rebuild cohort was used instead.

| Lexical registration warning | A modules | B modules |
|---|---:|---:|---:|
| attribute | 3,130 | 2,848 |
| initialize | 0 | 0 |
| instance | 3,183 | 2,886 |
| simp_set | 194 | 120 |
| syntax_macro_notation | 110 | 50 |

Flags overlap, mask comments/strings and are warnings rather than proof of elaboration safety. Ten examples per nonempty flag and per classification are in [classification evidence](../evidence/rh-archive-2026-12-08/classification.json). The full module/importer/flag table remains in `classification-v2/classification.sqlite3` on the drive.

Classification v2: 66.065 s internally / 67.270 s supervised; peak 1,098,989,568 RSS bytes. Independent checks (seed 20261208): 400/400 sampled A/B labels and 200/200 exact fan-outs agree; all 20,270 held-A witnesses validate. Check wall 4.530 s. [Graph validation](../evidence/rh-archive-2026-12-08/independent-graph-validation.json).

## Observed candidate; zero accepted reduction

Only aggregator import lines are edited. Deleted import bridges are replaced with their surviving dependency frontier; the retained Main reachability set, DAG and import postorder are preserved. The first proposed v1 edit format was superseded before execution. Native fixtures verify a live bridge is retained and direct minimal-setup compilation matches stock Lake bytes.

| Root import-closure scope | Modules | Code lines | LeanLean tokens | Compiled-record occurrences |
|---|---:|---:|---:|---:|
| Original cache |175,187|15,531,759|237,123,043|1,945,519|
| Source-verified, unpublished A002 |175,182|15,531,523|237,119,264|1,945,474|
| Observed candidate difference (not accepted) |5|236|3,779|45|
| Accepted saving |0|0|0|0|

The removed payload is 244 code lines / 3,779 tokens. Header expansion adds eight code lines, giving the net 236-line difference. Frozen owner-cone counts are not recomputed after the cut. The emitted project and these source counts are actual, but remain unaccepted until the complete gate passes.

Removed modules:

- `Development.AutomorphicArithmetic.AutomorphicVarieties.SmallClassNumbers.ClassNumberThree`
- `Development.AutomorphicArithmetic.AutomorphicVarieties.SmallClassNumbers.CorGKOf`
- `Development.AutomorphicArithmetic.AutomorphicVarieties.SmallClassNumbers.LenEqZeroIff`
- `Development.AutomorphicArithmetic.AutomorphicVarieties.SmallClassNumbers.OnePoint`
- `Supplements.Kernels.MainTheoremsCritical`

The only edited source is `Supplements.Kernels.MainTheoremsAll`; `Main` is unchanged. The source/config/link SHA audit checked 175,185 retained entries with no missing, extra or unplanned changes. [Source audit](../evidence/rh-archive-2026-12-08/A002-source-edit-audit.json).

Compiled provenance: 45 occurrences removed, 39 canonical names disappear, zero canonical-owner moves. All five retained compiled records in Main are exactly unchanged; the aggregator has zero. Three removed `eq_1` occurrences have names in the frozen cone and remain in surviving copies. Retained import postorder is identical, excluding other owner changes. [Full name/module/type-hash ledger](../evidence/rh-archive-2026-12-08/A002-compiled-inventory-audit.json).

| Required check | Result |
|---|---|
| Incremental source build | Pass, 2 modules |
| Exact source/config/link plan | Pass, 175,185 entries |
| Rebuilt compiled inventory | Pass, 5 unchanged records |
| Fresh stock replay of rebuilt modules | Pass, 2 modules |
| Stock axiom audit | Pass, 5 targets |
| Exact elaborated target statements | Pass, 5 targets |
| Unchanged-module stock replay coverage | Incomplete, 173,439 missing / 0 mismatches |
| Complete gate / publication | No |

Every target reports exactly `propext`, `Classical.choice`, `Quot.sound`. Statements and owners match the original. Main’s `.olean`, `.ilean` and generated C output are also byte-identical to the original verified-copy manifest. [Target gates](../evidence/rh-archive-2026-12-08/A002-target-gates.json), [stock replay](../evidence/rh-archive-2026-12-08/A002-rebuilt-replay.json). No kernel or statement failure and no semantic restore/bisection.

## Measured mechanics and resource timeouts

APFS clones share verified immutable payload blocks. No allocated-size cap is used. Minimal per-module ModuleSetup preserves package/library options and avoids the projected 1–1.93 TB transitive Lake setup forest. Only affected modules rebuild.

| Completed A002 operation | Wall seconds | Peak RSS bytes |
|---|---:|---:|
| Clone 1,016,518 entries / 108,956,133,509 logical bytes | 358.112 | 228,163,584 |
| Build Main | 2383.247 | 15,335,800,832 |
| Build Supplements.Kernels.MainTheoremsAll | 2199.124 | 15,816,704,000 |
| Stock replay of both rebuilt modules | 4027.799 | 16,272,392,192 |
| Baseline target audit | 1691.687 | 18,045,534,208 |
| Candidate target audit | 1696.378 | 18,930,581,504 |

A001 hit its initial 1,200 s module budget in import finalization (1,201.021 s, peak 15,523,299,328 bytes, no Lean diagnostic). Its stopped workspace was erased before A002. A002 allowed 2,400 s per import-heavy step. The initial baseline audit then hit that cap (2,401.085 s, peak 16,500,506,624 bytes), still before producing a result. Both SIGTERMs came from the tool’s documented time supervisor. Resource failures caused no proof bisection or semantic restore.

The audit sample shows interpreted extension initialization repeatedly walking `lean_mark_mt`. The pinned [Lean Environment source](https://github.com/leanprover/lean4/blob/819816b2e0a3bf405af45ae5c7af2491d8f5bee6/src/Lean/Environment.lean#L2382) documents the process-lifetime `leakEnv` policy. A SHA-bound archive helper changes only that memory flag; the common Native helper and every axiom/statement algorithm byte remain unchanged. The completed baseline audit took 1,691.687 s versus the previous 2,400 s noncompletion, a greater-than-1.41x speedup lower bound. Native fixtures compare output and still reject a forbidden axiom.

Lean `#eval` captures ordinary stdout. New replay chunks therefore write flushed file-backed marker sidecars and fsync them before committing completed prefixes. Stock checker calls are unchanged; exact-script validation accepts the old known v1 and sidecar v2 forms. All 1,128 old module receipts validate. A native regression stops only after a real stock completion marker appears and verifies it survives SIGTERM. Raw sources, ordinary output and markers are separate immutable artifacts; build outputs are fsynced before future checkpoints.

## Class B: plan only

Every B module has an exact root/in-cone fan-out, source lines/tokens, flags and time estimate in [b-fanout.csv.gz](../evidence/rh-archive-2026-12-08/b-fanout.csv.gz). Full B removal would affect 135,525 surviving root modules / 118,352 in-cone import closures. Historical aggregate source/replay projections are 2,713,490.8 s / 1,862,352.0 s, excluding the existing baseline gap. No full-class batch is admitted.

The first ten contiguous fan-out-ranked groups share expensive importer rebuilds, at most 100 deletions / 300 rebuilt roots each. Estimates independently use the frozen baseline; recompute after any acceptance. Other modules use historical 20.004631 build s/module and 13.741759 replay s/module. Full importers use measured Main 2,383.247 s / MainTheoremsAll 2,199.124 s builds and 2,013.900 s average replay. Each group reserves 6,000 s for clone, fresh audits and finalization. These are projections, not source-safety claims.

| B group | Deleted modules | Root rebuilds | In-cone fan-out | Build estimate s | Replay estimate s | Fixed budget s | Total estimate s |
|---|---:|---:|---:|---:|---:|---:|---:|
|1|100|55|53|3463.5|2756.0|6,000|12219.5|
|2|100|211|193|8763.3|6899.8|6,000|21663.2|
|3|100|260|225|9743.6|7573.2|6,000|23316.7|
|4|100|84|72|6222.8|5154.6|6,000|17377.4|
|5|75|300|251|10543.8|8122.8|6,000|24666.6|
|6|98|298|261|10503.7|8095.4|6,000|24599.1|
|7|55|297|245|10483.7|8081.6|6,000|24565.4|
|8|78|300|234|10543.8|8122.8|6,000|24666.6|
|9|57|300|230|10543.8|8122.8|6,000|24666.6|
|10|45|295|221|10443.7|8054.1|6,000|24497.9|

Groups cover 808 B modules; 7,534 remain ungrouped, with the full ranking retained. No B execution: the first group needs 12,219.45 s (3 h 23m39 s), exceeding the 2 h 28 remaining after candidate checks, independently of missing baseline coverage. [Batch plan](../evidence/rh-archive-2026-12-08/b-batch-plan.json).

## Local checks and hosted-CI guard

The one workflow `.github/workflows/stage1-fixtures.yml` has only `workflow_dispatch`, no push/PR triggers. It is also repository-wide `disabled_manually` (disable API HTTP 204), protecting older branches until the source change lands. Read-only API reconfirmation found one disabled workflow. No hosted dispatch/re-run occurred; re-enabling or triggering requires the maintainer's explicit OK.

| Local checks | Passed | Wall s | Peak RSS bytes |
|---|---:|---:|---:|
| Planner |165; 5 native-only skips separately exercised|1.273 test time|—|
| Lean 4.35.0 kernel/native | 12 | 391.269 | 3,589,308,416 |
| Lean 4.34.1 kernel/native | 12 | 449.610 | 3,623,665,664 |
| Lean 4.33.1 kernel/native | 3 | 154.316 | 3,594,256,384 |
| Lean 4.33.1 archive cut / durable marker / audit-policy native suite |2|83.955|1,854,865,408|

Planner collected 170 tests. Initial 4.35 failures exposed obsolete internal-only candidate checks in probe/sweep; both now use the shared guarded-external policy before creating output. The entire failed pin suite was rerun and passed. An initial minimal-setup JSON canary required explicit empty importArts/dynlibs/plugins; after correction it passed before any archive build. Full-tier/Comparator checks were not requested and are not claimed.

Exact planner command (worktree above, Python 3.13, drive TMPDIR, native flags unset):

```sh
/opt/homebrew/bin/python3.13 -B -m unittest -v \
  stage1.fixture.PlannerFixtures stage1.test_mechanics stage1.test_sweep \
  stage1.test_references stage1.test_reference_explain stage1.test_export_capture \
  stage1.test_expected_inventory stage1.test_archive stage1.test_archive_modules \
  stage1.test_archive_cut stage2.test_measure stage2.test_folding stage2.test_costs \
  stage2.test_scheduling stage2.test_external
```

Pinned kernel commands ran serially under caffeinate/shared lock, with PATH/LEAN_SYSROOT set to each exact pin, LEAN_NUM_THREADS=1, caches/TMP/output on the drive and volume/RSS/free-space guards:

```sh
STAGE1_FIXTURE_PIN=leanprover/lean4:v4.35.0 STAGE1_FIXTURE_TIER=kernel \
  /opt/homebrew/bin/python3.13 -B -m unittest -v stage1.fixture.IntegrationFixtures
STAGE1_FIXTURE_PIN=leanprover/lean4:v4.34.1 STAGE1_FIXTURE_TIER=kernel \
  /opt/homebrew/bin/python3.13 -B -m unittest -v stage1.fixture.IntegrationFixtures
STAGE1_TEST_ARCHIVE_NATIVE=1 /opt/homebrew/bin/python3.13 -B -m unittest -v \
  stage1.test_archive.ArchiveNativeFixtures
STAGE1_TEST_ARCHIVE_NATIVE=1 /opt/homebrew/bin/python3.13 -B -m unittest -v \
  stage1.test_archive_cut.ArchiveCutNativeFixtures
```

[Planner receipt](../evidence/rh-archive-2026-12-08/local-planner.json), [pin matrix](../evidence/rh-archive-2026-12-08/local-kernel-matrix.json), [late native receipt](../evidence/rh-archive-2026-12-08/local-late-native.json).

## Resources, cleanup and current checkpoint

Floors: internal 15,000,000,000 / external 60,000,000,000 bytes, each with 11,000,000,000-byte stop reserve. RSS hard 36 GiB; archive jobs stop at 32 GiB. One heavy job at a time, caffeinate, fixed external UUID `D0DCBEDE-E931-47B9-8A61-95E5E535EC06`, ownership required; no missing-mount/internal fallback.

| Host free-space measurement | Internal bytes | External bytes |
|---|---:|---:|
| Block start |176,501,223,424|359,250,182,144|
| Before A001 scratch erase |176,286,658,560|356,501,573,632|
| After A001 scratch erase |176,253,710,336|356,863,176,704|
| Latest sample (2026-12-08T07:09:55.152930+00:00) |175,816,454,144|353,432,428,544|

Only erased `${RUN_VOLUME}/stage1-runs/rh-archive-1208/candidates/A001/work`: stopped unpublished scratch, with protected current links checked and all records retained. Real external host delta +361,603,072 bytes; internal delta -32,948,224 bytes, with no internal erase. Host deltas include other jobs and APFS shared-block effects. Baselines, current links, caches and A002 pending-gate workspace remain. [Erase receipt](../evidence/rh-archive-2026-12-08/A001-erase.json).

Peak recorded owned RSS 18,949,783,552 bytes. Lowest recorded internal free 175,307,481,088. This includes retained supervisor and host samples. Lowest recorded external free 353,417,924,608. No resource-floor or 36 GiB breach. No new project baseline build.

Original baseline stock replay: 1,741/175,187, 173,446 remaining. This continuation added 613 completed modules. Measured continuation rate: 14.468 s/module over 8868.740 s. Linear remaining estimate: 2,509,376 s / 29.04 days; uninterrupted projected finish 2027-01-06 08:12 UTC. This is a sample extrapolation, not a guaranteed finish; larger import contexts can be much slower. Historical comparison: 15,170.902 s / 1,104 new modules =13.741759 s/module.

All mutable runs: `${RUN_VOLUME}/stage1-runs/rh-archive-1208`. Baseline checkpoint: `rh-archive-1207/checkpoints/kernel/kernel.sqlite3`; immutable replay project: `rh-archive-1207/closure-project`. Candidate: `rh-archive-1208/candidates/A002/work`, records alongside it. Gate components are checkpoints, not a publisher. No RH current link was created.

## Pins and exact resume command

Lean 4.33.1 `819816b2e0a3bf405af45ae5c7af2491d8f5bee6`; Mathlib `0df444a360eaa60ab8c11dca51a86af692955474`. Input source/cache pins and restoration hashes remain in [the previous archive report](STAGE1-RH-ARCHIVE-2026-12-07.md). Frozen runtimes have per-file SHA manifests; A002 build/replay used v3, resumed audit/continuation v7. Common Native source is unchanged.

Resume original baseline replay for a new six-hour block (the current block is stopped):

```sh
source ${RUN_VOLUME}/stage1-runs/rh-archive-1208/resume-env.sh
nohup /usr/bin/caffeinate -dimsu /opt/homebrew/bin/python3.13 -B \
  ${RUN_VOLUME}/stage1-runs/rh-archive-1208/resume-baseline-replay.py \
  --seconds 21600 --chunk-size 16 --chunk-seconds 1200 \
  > ${RUN_VOLUME}/stage1-runs/rh-archive-1208/logs/kernel-resume-next.log 2>&1 &
```

This block used `--until-utc 2026-12-08T07:09:00Z` instead of `--seconds`. The script refuses more than eight hours. Each chunk commits an ordered completed prefix with compiled SHA-256, pinned stock source, exact known script and marker/source/output hashes. No baseline/source rebuild is needed. Rerun candidate `coverage` against the expanded checkpoint before considering publication; never treat missing receipts as a pass. Full reproducibility records and SHA index are under [docs/evidence](../evidence/rh-archive-2026-12-08/sha256.json).

Recheck the retained candidate coverage after the replay job stops (no rebuild or repeat target audit):

```sh
source ${RUN_VOLUME}/stage1-runs/rh-archive-1208/resume-env.sh
/opt/homebrew/bin/python3.13 -B -m stage1.archive_cut coverage \
  --baseline-run ${RUN_VOLUME}/stage1-runs/rh-archive-1207 \
  --source ${RUN_VOLUME}/stage1-runs/rh-archive-1207/baseline-cache \
  --project ${RUN_VOLUME}/stage1-runs/rh-archive-1208/candidates/A002/work \
  --classification ${RUN_VOLUME}/stage1-runs/rh-archive-1208/classification-v2 \
  --cohort ${RUN_VOLUME}/stage1-runs/rh-archive-1208/classification-v2/a-cohort-low-fanout-2.json \
  --toolchain ${RUN_VOLUME}/cold-2026-11-30/lean-4.33.1-darwin_aarch64 \
  --out ${RUN_VOLUME}/stage1-runs/rh-archive-1208/candidates/A002/records \
  --seconds 180
```

The final stop is a documented wall-clock-budget stop, not a Lean diagnostic or kernel failure. [Final coverage](../evidence/rh-archive-2026-12-08/A002-coverage-final.json), [closeout](../evidence/rh-archive-2026-12-08/block-closeout.json), [final partial chunk](../evidence/rh-archive-2026-12-08/baseline-final-partial-chunk.json). The local fixture drivers retain the exact environment and serial guard setup: [pin matrix driver](../evidence/rh-archive-2026-12-08/local-kernel-job.py), [late native driver](../evidence/rh-archive-2026-12-08/local-late-native-job.py).
