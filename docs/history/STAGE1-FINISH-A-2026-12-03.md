# Stage 1 PR D — finish class A, explain class C

**2,102 additional Nonvanishing class A commands removed; 87 retained, with individual necessity unresolved.** The complete unchanged kernel-tier gate and independent source/inventory checks passed. `nonvanishing-current` points to `${HOME}/stage1-runs/finish-a-1203/nonvanishing-recovered-a/result`. Readable GRH is unchanged. Branch `codex/stage1-finish-a` stacks on open PR #8 (`d17ead3`); no merge, project baseline rebuild, new cone computation or paid resource.

## Closure results

Before means the verified PR C current result. Files, measured lines and LeanLean tokens use the same original root-package closure; compiled records include repeated generated records. Dependency packages are excluded.

| Project / metric | Before PR D | After PR D | Removed |
|---|---:|---:|---:|
|Nonvanishing files|2,924|2,924|0|
|Nonvanishing lines|437,063|402,864|34,199|
|Nonvanishing compiled records|52,344|49,412|2,932|
|Nonvanishing LeanLean tokens|5,771,999|5,248,718|523,281|
|Readable GRH files|803|803|0|
|Readable GRH lines|298,537|298,537|0|
|Readable GRH compiled records|64,528|64,528|0|
|Readable GRH LeanLean tokens|4,492,258|4,492,258|0|

All 2,102 newly accepted commands are class A. No B or C deletion or hint stripping was added in PR D. [Independent final validation](../evidence/finish-a-2026-12-03/nonvanishing/nonvanishing-recovered-a/independent-result-validation.json). The collector reconstructed exact source bytes from the original baseline and plan, remeasured counts, checked baseline immutability, statements, export hashes and the final exact compiled inventory. Both baselines and the previous verified results remain.

| Remaining-A accounting | Commands | Source lines | LeanLean tokens | Assigned compiled records |
|---|---:|---:|---:|---:|
|Starting withdrawn proposals|2,189|36,346|560,506|3,056|
|Accepted in PR D|2,102|34,199|523,281|2,932|
|Retained proposals|87|2,147|37,225|124|

The proposal record counts use the original command ownership assignment; the lazy-helper side effects discussed below are additional context, not an individual necessity proof.

## Class A search and failures

The initial 640-affected-module strategy passed three build/inventory checkpoints (265, 332, 368 cumulative commands). A measured forecast showed twelve such batches would still leave 1,479 commands. A known owned watcher stopped it at the third passed checkpoint. It published no new cuts and independently reconstructed the prior verified fallback; this was not a classification failure.

The all-2,189-command attempt compiled 2,899 affected modules, then failed exact inventory in 25 modules: 20 extra and 17 missing generated records. Lazy `congr_simp` realizations moved ownership, `_proof_*` helpers appeared, and `_simp_*` names renumbered. This is a compiled-state classification gap. No inventory condition or kernel check was relaxed. A second admission was refused with 32.86 GB free against 43.03 GB required. [Complete failure context and differences](../evidence/finish-a-2026-12-03/nonvanishing/inventory-failure/REPORT.md).

The successful primary retry conservatively retained 72 attempted commands in implicated source groups plus 15 source dependencies, and accepted the other **2,102 commands**. It forecast 17,020,009,067 bytes for 731 edited / 2,898 affected modules. One edited-module rebuild and one zero-module warm verification preceded the complete fresh kernel replay (699.062 seconds).

The first continuation selected 23 commands / 305 affected modules / 1,716,609,334 forecast bytes. All compiled, but inventory failed in 11 modules (7 extra / 10 missing records). Its ten-command bisection exhausted a 296-second reserved rebuild budget. A narrower continuation selected 11 commands / 101 affected modules; all compiled, but inventory failed in five modules. Its six-command bisection exhausted a 304-second reserved rebuild budget. Both accepted zero; neither timeout establishes that the tested command is necessary. Their unchanged fallbacks independently reconstructed the primary result.

A read-only audit then retained the five directly implicated commands plus six dependencies from that narrow failure. The bounded greedy planner selected no group at the tested limits 8, 16, 32, 48, 64, 80 and 96; at 128 it selected a distinct three-command group affecting 124 modules and forecasting 748,925,919 bytes. This is a measured heuristic frontier, not a proof of minimum possible fanout. A final single-candidate control tested that group, with at most one edited build plus final warm verification. It compiled all 124 modules, then failed inventory in the three edited source modules: one extra and two missing records, all with keys in the frozen cone. It accepted zero; the two-rebuild-slot cap stopped further isolation, and its fallback remained the primary result. The global deadline reserved at least the final 30 minutes for CI/reporting.

The 87 remaining A commands are conservatively retained by inventory/source-dependency groups or bounded withdrawals. **They are not individually proved necessary.** Exact per-command reasons, failed trials and resource refusals are in each run’s `reference-results.json.gz`, `trials.json.gz` and restore/provenance receipts. A build-only checkpoint never becomes a published result. Darwin post-termination group-signal `PermissionError` diagnostics remain in timeout logs; owned Lean/Lake processes were checked stopped before subsequent work.

### Frozen-cone membership of the inventory discrepancies

An additional hashed audit matched every discrepancy key against the frozen original classification. The all-A failure had six missing and three extra record occurrences with cone keys. The three-command control reduced this to two missing / one extra, all with cone keys: `firstFamilyPhysicalRows.congr_simp` relocated from `FirstUnequalMovingEnergy` to `FirstChildWindowsPhysical`; a `firstCanonicalSecondEnergy.congr_simp` occurrence was missing from `FirstUnequalRetainedEnergy`. These are record/ownership discrepancies, not a proof that the constant vanished globally or that any individual command is mathematically indispensable. A source command can affect lazy helpers owned by another declaration, which the original command assignment missed. The unchanged gate rejects this relocation. [Full key/module audit and SHA-bound inputs](../evidence/finish-a-2026-12-03/nonvanishing/inventory-cone-membership-audit.json).

## Class C dependency breakdown

The full ledgers list every canonical C command, every recorded surviving source referrer, its original source range, why it survives, and the chain to an ultimate cone/policy anchor. Non-command and generated-family guards are explicit. Positions refer to the frozen original source. Coverage audits checked every surviving frozen edge, not a sample.

| Project | Canonical C | Live C | C lines, live | C tokens, live | Historical absences | Covered edges |
|---|---:|---:|---:|---:|---:|---:|
|grh|252|252|1,932|28,369|0|624|
|nonvanishing|4,057|4,052|72,716|1,113,649|5|316,265|

Five Nonvanishing rows (329 lines / 5,353 tokens) were already absent before this block; they are explicitly historical. Every live row has an ultimate anchor. Direct reasons below overlap and must not be summed. “In cone” includes conditional generated-family edges as well as literal source uses; the ledgers distinguish their evidence.

| Direct referrer/guard reason | GRH C commands | Nonvanishing C commands |
|---|---:|---:|
|Cone-owning referrer|208|1671|
|Generated helper of a cone command|0|91|
|Syntax / attribute / scoped / initialize|5|466|
|Instance|0|12|
|Unmapped command|0|0|
|Unmapped source position|0|19|
|Non-command generated-family guard|62|54|
|Unaccepted A referrer|0|43|
|Unaccepted B referrer|0|74|
|Surviving C dependency|63|3185|
|Other ordinary command|0|0|

Of the live commands, 119 GRH / 3,014 Nonvanishing have at least one resolved `.ilean` referrer in the primary result; 202 / 2,451 have conditional generated-family support. These sets overlap. Nine GRH / 22 Nonvanishing rows have no mapped command referrer and are retained by explicit guards. The final control accepted zero, so these ledgers still describe the exact current source.

### Relax one rule alone

These are **hypothetical graph results, not accepted deletions or proof-validity claims**. A policy-retained referrer becomes eligible and its own callers are checked to a fixpoint; it is not simply assumed to vanish. Cone constants and all other policies remain mandatory. Guard rows remove only that named kind of conservative edge. B-hint relaxation assumes every authorized B edit succeeds, although the actual search accepted zero. Counts overlap across rows.

| Rule relaxed alone | GRH C → A | GRH lines | Nonvanishing C → A | Nonvanishing lines |
|---|---:|---:|---:|---:|
|Syntax / attributes / scoped / initialize|0|0|188|2,844|
|Instances|0|0|3|4|
|Unmapped commands|0|0|0|0|
|Cone-owning generated helpers (mandatory)|0|0|0|0|
|Generated-family guards|177|1,711|3,124|59,942|
|Unmapped source-position guards|0|0|0|0|
|Unresolved lexical guards|6|27|211|4,129|
|Other ordinary retained commands|0|0|0|0|
|Unaccepted A commands|0|0|0|0|
|All authorized B hint removals succeed|0|0|12|182|

The largest hypothetical gain comes from generated-family guards. The actual inventory failures above show why removing those guards without more precise ownership evidence would be unsafe under the unchanged gate. Relaxing syntax/attributes unlocks 188 Nonvanishing C commands, compared with 261 only under the stronger, optimistic assumption that every such anchor vanishes. Source effects of syntax, attributes and initialization beyond constant references are outside this syntactic graph.

### Top 20 referrers

Both complete rankings, with resolved / lexical-possible / conditional-generated line counts, are in the project reports. Scores count distinct directly supported C lines, not exclusive necessity.

- **grh:** [all 20 referrers](../evidence/finish-a-2026-12-03/grh/class-c-explanation/REPORT.md), [complete per-command ledger and input bindings](../evidence/finish-a-2026-12-03/grh/class-c-explanation/README.md).
  - `New.firstColumnExponent`: 76 C lines; in_cone; 0 resolved / 76 conditional-generated lines.
  - `New.multinomialMonomial`: 68 C lines; other:class_C_dependency; 0 resolved / 68 conditional-generated lines.
  - `New.preimageLattice`: 67 C lines; in_cone; 0 resolved / 67 conditional-generated lines.
- **nonvanishing:** [all 20 referrers](../evidence/finish-a-2026-12-03/nonvanishing/class-c-explanation/REPORT.md), [complete per-command ledger and input bindings](../evidence/finish-a-2026-12-03/nonvanishing/class-c-explanation/README.md).
  - `OAI.InitialMeanSquare.HasInitialCanonicalDensityAtRadius.retained_source`: 540 C lines; other:class_C_dependency; 430 resolved / 0 conditional-generated lines.
  - `OAI.InitialMeanSquare.HasInitialCanonicalDensity.retained_source`: 508 C lines; other:class_C_dependency; 398 resolved / 0 conditional-generated lines.
  - `OAI.FourierBridge.logProfile`: 481 C lines; other:class_C_dependency; 0 resolved / 481 conditional-generated lines.

## Class B hint-stripping post-mortem

[Ten exact failures, source snippets, hint edits, source/log hashes and full diagnostics](../evidence/finish-a-2026-12-03/hint-postmortem/REPORT.md) cover four GRH and six Nonvanishing trials. All ten transforms replay exactly from immutable source and parser authorization. Nine are proof failures after valid hint-only changes: no transform or classification bug is demonstrated by those examples. Hint-only use does not imply the hint is redundant. One Nonvanishing trial deleted `exceptional_core_log` while `actual_nominal_cancellation` survived with a term reference: a conditional eligibility/application bug, already guarded in PR C `7016bd8`. No mechanically malformed hint transform is demonstrated. No fresh control rebuild was run, so no universal indispensability claim is made.

| Search coverage | GRH | Nonvanishing |
|---|---:|---:|
|Canonical B commands|27|142|
|Distinct commands touched|9|24|
|Isolated failures|4|21|
|Accepted removals|0|0|

Five touched GRH commands were in a time-stopped batch. Eighteen GRH and 118 Nonvanishing B commands were unattempted, not proved necessary. [Coverage audit](../evidence/finish-a-2026-12-03/hint-postmortem/coverage.json).

## Resources and cleanup

One owned heavy job at a time; internal free-space admission before every copy/build/export; hard floor 15 GB, shutdown reserve 11 GB, owned RSS budget 36 GiB. No allocated-size cap was used. Prospective build writes use affected existing root artifacts/source plus 25%, 64 KiB per module and 64 MiB metadata. Missing initial measurements refuse admission. Invalidated artifacts are included in later forecasts.

| Attempt | New accepted A | Build starts / slots | Wall s | Peak GiB | Min free GB | Free after GB |
|---|---:|---:|---:|---:|---:|---:|
|finish-a|0|3 / 3|3997.6|17.74|34.368|44.039|
|all-a|0|1 / 2|5987.9|17.86|29.337|32.868|
|recovered-a|2102|2 / 2|8747.0|15.90|31.230|38.677|
|small-a|0|2 / 2|1243.0|17.40|43.871|44.900|
|narrow-a|0|2 / 2|910.4|17.02|43.985|44.115|
|three-a|0|1 / 1|689.0|14.18|42.696|43.479|

Build starts include a zero-module final warm verification where used. Slots can also include a refused admission. Interrupted builds count as started, not passed. Per-attempt peak/minimum is the more conservative of the tool and outer supervisor. No timeout is counted as an inventory or proof rejection.

Block start free: **34,509,078,528 B**. Minimum observed across owned work: **29,336,858,624 B**; peak owned/tool RSS: **17.86 GiB**. Publication sample (2026-12-03 16:35:25 UTC): **43,615,375,360 B free**. Other jobs remained running; these are host-volume observations, not exclusive physical allocations.

Only failed-candidate scratch and two exact user-approved setup-file exceptions were erased. Baselines, current results, unchanged setup state, caches, logs, receipts, provenance and evidence remain. W006/W012 were untouched.

| Exact setup exception | Host free before B | Host free after B | Observed change B |
|---|---:|---:|---:|
|3,678 generated files in two stopped unpublished PR D candidates|32,110,133,248|45,570,183,168|+13,460,049,920|
|1,005 generated files in three older stopped unpublished candidates|43,469,213,696|47,287,844,864|+3,818,631,168|

[3,678-file audit](../evidence/finish-a-2026-12-03/approved-failed-setup-erase/result.json); [1,005-file audit](../evidence/finish-a-2026-12-03/approved-old-failed-setup-erase/result.json); [exact paths/manifests and interim review](STAGE1-INTERIM-CLEANUP-2026-12-03.md). The first exception preserved 355,524 protected metadata entries and 2,899 baseline setup hashes. The second preserved 12,411 entries and 990 input setup hashes; all 8,456 retained setup files had been checked for failed-path references. Larger recovery by the user’s other agent is not attributed to these erases. APFS sharing and concurrent writers mean logical sizes are not real savings. New failed-candidate setup files remain protected; neither exception authorizes a broader erase.

Read-only C runs took 18.7 s / 39.9 s, with approximately 0.47 / 1.89 GiB peak RSS; no elaboration, project build or cone computation. Final ledgers bind exact input/accepted-plan/gate hashes and their runtime commit. Raw evidence and logs remain under `~/stage1-runs/finish-a-1203`; compressed published receipts retain their hashes.

## Validation and reproduction

**77 pure tests pass**, including refusal to copy/build/export at the exact prior 9,255,538,688-byte breach and the new invalidated-artifact footprint regression. Both pinned local kernel suites passed before the last resource-bookkeeping changes: 4.34.1 in 253.532 s and 4.35.0 in 344.937 s. Explicit stream comparisons passed both pins, each in about 15 seconds: import and stream returned the same 38 declarations and owners. Stream wall times were 4.46 / 4.36 s versus import 7.15 / 6.13 s on this tiny fixture; these are not large-project benchmarks. [Stream receipts](../evidence/finish-a-2026-12-03/stream-checks).

Final hosted fixtures run after publication, serialized as planner (2 min), Lean 4.35 kernel/stream/full (10 min), then Lean 4.34 kernel/stream/standalone-full (10 min): **22 runner-minute maximum**, within the 30-minute block cap. Included quota or a $0 spending limit was confirmed. The final run URL and kernel/full tier outcomes are recorded in the PR description and [branch checks](https://github.com/obartra/proof-reducer/actions?query=branch%3Acodex%2Fstage1-finish-a). Disposable Linux fixtures use their explicit 8 GB test profile; internal Mac/retained runs keep the hard 15 GB floor.

Use the [reference continuation and C-analysis CLI instructions](../../stage1/README.md#reference-aware-pruning-opt-in-stacked-on-the-full-sweep) with the retained baselines, frozen cones/reference graphs and a **new disjoint output**. Exact arguments and runtime source bindings are in each run’s published `spec.json`, `job.json` and `source-reference.json`. The primary used `--restore-inventory-from nonvanishing-all-a`; the final control used `--restore-inventory-from nonvanishing-narrow-a`. These reuse hashed failure diagnostics only; unverified sources/artifacts are not trust inputs. All nine PR #8 gate/helper files and the `check_inventory` AST remain unchanged: [invariance receipt](../evidence/finish-a-2026-12-03/gate-invariance.json).

The remaining limit is explicit: 87 A commands have unresolved individual necessity, and no policy relaxation or additional hint removal is claimed verified. The C rankings identify where more precise generated ownership and reference evidence could help a future attempt; this block does not weaken the gate.
