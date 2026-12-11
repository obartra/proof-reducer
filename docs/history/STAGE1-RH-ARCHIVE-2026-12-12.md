# RH archive replay profiling and B-priority block

```sh
S="$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v10/rh-service"
"$S" status all
"$S" status profile
"$S" stop replay
"$S" stop component
"$S" stop class-b
"$S" stop profile
"$S" stop all
# Resume individual services after inspecting their checkpoints:
"$S" start replay
"$S" start component
```

Block started2026-12-09 15:35:42 UTC; deadline 23:35:42 UTC. This branch stacks
on PR 19. Workspaces, caches, temporary files, logs and receipts remain on the
verified ProofReducer volume. Internal 15 GB/external 60 GB floors plus 11 GB stop
reserves, 36 GiB owned RSS, no hosted CI, paid services, merges or public release.
A005 local rebuilt-kernel publication is explicitly requested, conditional on
all gates. Export remains unpushed.

## Block start

Baseline replay 7,244/146,440; A005 source 93/93,rebuilt replay 89/93. Four remaining
replay modules and the target gates remain. Free 133,214,732,288 internal /
337,009,369,088 external bytes. Existing v8 sampled peak 20,178,157,568 bytes
(18.79 GiB) spans the preceding service epoch. Current policy HID-idle, two
baseline workers plus A005. No initial job was restarted.

The 7,389-module B plan already aborted its first canary on a namespace-only
source dependency omitted by `.ilean` constant-reference metadata. This block
will retain required namespace owners before a fresh attempt, preserving the
failed plan/logs/receipts. Counts may decrease; an unchanged known-failing cut
will not be presented as a corrected candidate. The same strict 1% abort and
mandatory gates apply.

| Tier | Modules removed | Net lines removed | Tokens removed | Status at 23:28 UTC |
|---|---:|---:|---:|---|
| accepted kernel, RH archive |0|0|0|unchanged baseline replay pending|
| rebuilt-kernel, A005 |71|4534|74838|all mandatory gates passed; includes prior A002|
| rejected, namespace-aware B |7341|461825|7399192|later source window aborted; no result|

## Release tier policy

openai/math Nonvanishing and readable GRH results are at the accepted kernel
tier. RH archive results are at the rebuilt-kernel tier: every rebuilt module
is built and kernel-replayed, axioms audited and target statements diffed
exactly. Unchanged modules come from the pinned upstream build; their full
replay is pending. A candidate with incomplete rebuilt-module or target gates
is projected, not rebuilt-kernel. Export must state replay coverage at export
time. Current start coverage is 7,244/146,440 proof-owner modules.

## Measurement outcome

The complete profile is below. Baseline replay remains one stock worker.
B aborted under the prescribed rule. A005 has completed its rebuilt-module
replay and awaits the target audit; it is not yet a gated result.

## Corrected B plan and scheduling preparation

Namespace-owner retention checked 1,083 pinned source files and restored 48
modules, including the missing `GlobalTheory.LocalDivisor` provider. Constant
references were closed transitively again after each restore. Source bodies
remain unchanged. This supplements `.ilean` references with conservative
namespace-open retention; it is not a complete elaboration dependency oracle.

| Plan | Removed modules | Net lines | LeanLean tokens | Rebuilds | Canary / later window |
|---|---:|---:|---:|---:|---:|
| Rejected source-constant-only B | 7389 | 464981 | 7455174 | 1035 | 21 / 52 |
| Namespace-aware B, projected | 7341 | 461825 | 7399192 | 929 | 19 / 47 |

The frozen one-worker estimate is 49,783.72 source seconds + 286,661.27 replay
seconds + 4,600 finalization seconds = 341,044.99 seconds (3.95 days). The
four-worker memory-adjusted model gives 239,801.45 seconds. Both are projections;
the actual canary and later source-failure windows remain mandatory.

The previous aborted B workspace was erased before any successor copy. Its
records remain. Real external free space changed from 336,963,710,976 to
337,315,319,808 bytes (+351,608,832); internal free changed from 134,065,876,992
to 134,198,243,328 bytes. No internal payload was erased.

Runtime v9 reserves one baseline worker and prioritizes B; the compiler pool
uses up to three B workers when idle and one while active, subject to aggregate
RSS, vnode capacity and actual dependency readiness. A005 keeps its checkpoints.
The upgrade waits for the current A005 replay transaction to complete; it does
not discard a running kernel check. Profiling is a separate read-only job under
the same scheduler. Every pool completion commits its own compiler receipt and
outputs before a dependent module is eligible.

## Replay experiment plan

Twenty-five modules are selected in five equal-import cohorts across import
depths 260, 326, 342, 369 and 461 (closure sizes 4,066, 10,508, 10,749, 12,108
and 19,387). Two additional deep points at >=80,000 and >=150,000 imports have
five-minute diagnostic budgets. These are censored observations if unfinished.
Stock, process-lifetime and exact shared-import modes record read, import/load,
declaration-check and cleanup timing separately, plus compiled input hashes,
per-declaration actions, statement/proof hashes, wall time and peak RSS. The
shared checker uses the pinned stock kernel replay implementation and the exact
same import records, including flags; it never adds other cohort modules to the
trusted base. Switching requires complete per-declaration agreement, >=3x
end-to-end speedup, <30 GiB sample RSS and native negative controls. Until then,
baseline replay remains stock per-module checking.

## 17:15 UTC milestone

Runtime v9 installed at 16:27:05 UTC after A005's MainConclusion replay
completed in 3,922.60 seconds. No build was interrupted. Eighteen native tests
passed in 13.577 seconds, including the profile's shared-import equality control,
rejection of unequal import contexts, and rejection of an invalid compiled proof.
Status aliases now point at replay-v9; the result publication alias is unchanged.

The namespace-aware B canary passed 19/19 source builds with zero failures.
The service continued and reached 31/929 rebuilds, zero rebuilt replay receipts.
The strict 1% rule remains active in each subsequent 47-module window. These
builds are progress, not published savings. The canary-adjusted admission model
is 475,487.96 seconds total (5.50 one-worker days), retaining the frozen kernel
reserve rather than extrapolating the small source canary across the archive.

A005 is 90/93 rebuilt replay receipts, checking Supplements.Kernels.MainTheorems;
all 93 source builds remain complete. The last three large replay calls and the
axiom/statement gates remain. A conditional 20:11–22:00 UTC publication window
uses the last completed large replay and prior audit timing; the current call
is right-censored and the window is not a completion commitment.

The first 15 profile modules completed all three modes. Stock: 667.77 seconds
(80.87 modules/hour), peak 5.70 GiB. Shared: 233.17 seconds (231.59/hour), peak
5.36 GiB. Lifetime-per-process: 1,038.41 seconds (52.96/hour), peak 5.34 GiB.
The shared speedup is 2.86x on this incomplete sample; no strategy switch is
admitted. Stock measured 642.012 seconds loading imports, 2.069 seconds checking
declarations and 21.721 seconds explicit cleanup. Concurrent archive I/O makes
sample order/cache effects material; these measurements are not a solo maximum.

Baseline replay is 7,401/146,440. The v9 47.95-minute interval completed 40
modules at 50.05/hour with one baseline worker; this is preliminary, below one
hour. Holding that delivered rate constant gives 115.74 days remaining, excluding
future context changes. B and the measurements take priority; this is a
background upgrade, not a gate-completion promise.

Free space: 133,449,007,104 internal / 336,152,502,272 external bytes. v9 peak
20,705,492,992 bytes (19.28 GiB). No floor or RSS stop occurred. The planned
large B compiler modules all have historical same-module source-build receipts;
a follow-up admission calibration uses their observed RSS plus 25% and 1 GiB,
without lowering the 34 GiB aggregate watchdog or 36 GiB hard limit. Unknown
modules keep the conservative original estimate. Slow profile steps will be
recorded as censored instead of endlessly retried. The follow-up runtime drains
every candidate at completed transaction boundaries before installing.

## 19:15 UTC milestone and strategy decision

B is **aborted**, not a successful reduction. Its first 19 builds passed;
attempt 55 then failed after 54 successful source builds. The later window had
one failure among 36 attempts (2.78% > 1%). The scheduler obeyed the abort rule.
B was disabled explicitly; no bisection or successor was started. All results
for this B plan are rejected projections, with zero published savings.

The failing retained module is
`Development.AbelianVarietyTheory.Proofs.InertiaEigenvalues.EqOfHasSupportSingleton`.
Its source has a two-line namespace list:

```lean
open ... GlobalTheory.DZero
  GlobalTheory.DZeroHecke
```

The preflight captured only the first line. Deleting `IsDZHeckeGen` removed the
second namespace's provider. Lean reported unknown namespace
`GlobalTheory.DZeroHecke` at line 10, followed by unresolved `IrrGL` and
`HasSupport`. This is a namespace-preflight parser bug and a source elaboration
failure, not a kernel or statement failure. A multiline regression now passes;
it does not authorize or start another B attempt. Failure logs, exact command,
source specimens and progress remain in external forensic records.

All 25 comparison modules finished with identical per-declaration records in
stock, lifetime and shared-import modes: 392 compiled declarations per mode.

| Strategy, 25 modules | Wall seconds | Modules/hour | Peak RSS GiB | Uniform-sample ETA for 138,940 pending modules |
|---|---:|---:|---:|---|
| Stock repeated imports |2522.05|35.69|6.48|162.22 days, counterfactual sample mix|
| Shared exact imports |782.59|115.00|5.58|50.34 days only if every module were groupable|
| Separate process-lifetime imports |3891.83|23.13|5.58|250.34 days, counterfactual sample mix|

The stock run spent 1,842.942 seconds loading environments/imports (73.07%),
670.746 seconds in explicit cleanup (26.60%), 4.344 seconds checking declarations
(0.17%), and 0.281 seconds reading module data. Remaining startup/instrumentation
and unassigned overhead was 3.735 seconds. Import and cleanup, rather than proof
checking, explain this sample's throughput. Fixed ordering and concurrent I/O
make cold/warm cache effects material; this is one measured comparison, not an
isolated repeated benchmark.

| Import depth | Closure modules | Stock modules/hour | Shared modules/hour | Stock / shared peak RSS GiB |
|---:|---:|---:|---:|---:|
|260|4066|217.23|5297.71|3.33 / 2.71|
|326|10508|51.86|509.91|5.70 / 5.36|
|342|10749|75.69|92.56|5.46 / 4.38|
|369|12108|14.03|414.49|4.93 / 5.58|
|461|19387|31.52|35.57|6.48 / 4.43|

The measured cohort speedup is 3.22x, but it does not demonstrate a threefold
**whole-service** improvement. Exact-import cohorts of at least two modules,
within the tested <=20,000-module closure range, cover 27,742 pending modules:
19.97% by count, 17.06% by summed import-closure size (the coverage audit
during this milestone captured 138,936 pending modules; four receipts after
the fixed 19:15 snapshot). Optimistically assigning
all of them the five-module sample speedup gives only 1.16x under equal module
costs or 1.13x under import-context weighting. Two-module cohorts cannot in
general realize the five-module gain, so those forecasts are optimistic.
**Chosen service strategy: retain one stock per-module replay worker.** The
existing receipt validator and gate stay unchanged. A future general prefix or
fresh-root checker needs its own complete coverage and ownership audit.

The per-module phase/RSS data are in
[profile-modules.csv](../evidence/rh-archive-1212/profile-modules.csv), with full
names, depth, closure, phase times, single-module lifetime RSS and stock-cohort
RSS. The two deeper diagnostics (closures 90,682 and >=150,000) wait for RSS
admission while A005 runs; no deep timing is claimed yet.

A005 advanced to 91/93 replay receipts. MainTheorems replay took 5,488.09 seconds;
MainTheoremsAll began at 18:00:06 UTC. The remaining call, Main replay and target
gates are still mandatory. Baseline coverage is 7,500/146,440. Runtime v10
installed at 18:00:01, after all candidate transactions drained. Forty-five
local native/policy tests passed in 21.596 seconds. The 17:15–19:15 delivered
baseline rate is approximately 49.5 modules/hour; holding it constant gives
about 117 days. That includes profiling/maintenance contention and is not a
calendar commitment. B's execution ETA is withdrawn because its plan aborted.

Free space at this checkpoint: 134,310,416,384 internal / 334,924,730,368 external
bytes. v10 peak RSS 12,933,234,688 bytes; prior v9 peak 20,705,492,992 bytes is
retained in the block maximum. All floors and hard limits remain in force.

## Local export preview

Preview 1 is local, one fresh-history commit, zero remotes, and unpushed.
It records 7,401/146,440 baseline replay modules observed at 17:15 UTC. The scan
redacted historical local references and found zero residual secrets, emails,
personal paths or excluded references. Five size flags remain: four compressed
text evidence files (5.31–8.62 MB) and one 11.79 MB text ledger; no large binary
was flagged. Clean-environment local planner checks passed: 232 tests, 225 pass,
seven native skips. The final preview will use the final source head and fresh
coverage. No hosted CI or release push was performed.

The aborted namespace-aware B workspace was erased after copying forensic source
specimens and checking protected/current/publication references. External free
334,862,000,128 -> 335,284,183,040 bytes (+422,182,912); internal free
134,560,309,248 -> 134,538,821,632 bytes. All records remain. No internal erase.
The complete updated local planner matrix passes: 233 tests, 226 pass, seven
native skips. Runtime v10 remains frozen at 6e6d382; the source-only multiline
parser regression does not restart B or change any running gate.

## 21:15 UTC milestone

A005 is 92/93 rebuilt replay receipts, with Main running since 20:12:50 UTC.
MainTheoremsAll took 7,359.92 seconds. Applying that last completed time to Main,
then reserving the earlier 1,696-second target audit, gives a conditional
publication estimate around 22:44 UTC, before validation overhead. The active
call is right-censored; this is not a guarantee or permission to waive gates.
B remains aborted and disabled, with its failed workspace erased and records
retained. No successor exists.

All 37 profiling steps finished: 25 modules fully compared and two additional
stock diagnostics censored during import loading. They did not reach declaration
checking within their five-minute budgets; these are not replay receipts and
were not committed to baseline coverage.

| Diagnostic | Closure modules | Process wall seconds | Sampled peak RSS GiB | Outcome |
|---|---:|---:|---:|---|
| HypothesesNonemptyOfUnramifiedExponents |90682|300.53|3.55|import loading unfinished|
| TemperedProductOfSquareIntegrable |157676|300.88|4.05|import loading unfinished|

Their depths and complete names are bound in
[profile-deep-summary.json](../evidence/rh-archive-1212/profile-deep-summary.json).
Censored RSS is a partial-run peak, not the memory needed for a fully loaded
environment. The benchmark service is complete; its internal terminal label
`published` denotes finished measurements, not a published project result.
Stock baseline replay remains one worker; the selected strategy is unchanged.

Baseline coverage is 7,644/146,440. The latest two-hour window delivered 144
modules at 72.05/hour. Holding that delivered rate constant gives 80.26 days
remaining; the service's whole-epoch estimate is slower because it includes the
profile and maintenance intervals. Neither forecast includes future context or
activity changes.

Free space is 132,592,992,256 internal / 335,370,493,952 external bytes. v10 peak
RSS is 13,045,596,160 bytes; the block service maximum remains v9's
20,705,492,992 bytes. Minimum recorded internal space across the profiler/service
receipts is 126,893,461,504 bytes. No kernel, statement, RSS, disk-floor or
connection failure occurred in this block's baseline/A005 runs.

## Final scheduled checkpoint, 23:15 UTC

A005 completed 93/93 rebuilt-module stock replay receipts at 21:47:15 UTC.
Main took 5,665.67 seconds. Source build, exact source plan and inventory checks
are complete. The candidate axiom/exact-statement audit started at 21:47:16 UTC
and is still running; the pinned baseline audit is reused with its existing
hash-bound publication receipt. No target audit failure has been reported.
No A005 publication is claimed until this audit and publication validation pass.
Its prior 22:44 estimate is withdrawn. The candidate audit has a three-hour
step budget (until approximately 00:47 UTC); a point completion ETA is not
supported by an unfinished import/audit call.

The 71-module A005 cut includes A002's five modules. If it passes, the latest
baseline-to-result savings are 71 modules / 4,534 lines / 74,838 tokens, not the
sum of the two results. Incremental over A002: 66 modules / 4,298 lines /
71,059 tokens. Until then, only A002's 5 / 236 / 3,779 is rebuilt-kernel.
RH accepted-kernel savings remain zero. The B cut has no completion ETA because
it aborted; a new plan requires another authorized block.

Baseline replay is 7,760/146,440 (516 more than the block-start snapshot).
The latest two-hour window completed 116 modules at about 58/hour; holding that
rate constant gives 99.63 days remaining. Profile-only full-shared extrapolations
are not service ETAs. The one-worker baseline and A005 checkpointed service stay
running after this block. There were no baseline builds or gate relaxations.

| Resource | Block start | 23:15 checkpoint | Minimum recorded |
|---|---:|---:|---:|
| Internal host free bytes |133214732288|129863405568|126893461504|
| External host free bytes |337009369088|335367917568|334419001344|

Service peak RSS was 20,705,492,992 bytes (19.28 GiB). The export's separate
self peak was 1,668,235,264 bytes (1.55 GiB); even their sum is below 36 GiB.
The hard 15/60 GB floors, 11 GB shutdown reserves and 34 GiB service watchdog
were retained. No disk-floor, RSS, USB or actual kernel/target-statement failure
was recorded in this block. The B failure is a source elaboration failure.
Two failed B workspaces were erased with records preserved; measured external
free changes were +351,608,832 and +422,182,912 bytes. No internal erase occurred.

Local checks: 233 planner/pure tests (226 passed, seven native skips); 45
native/policy maintenance checks passed, including deliberately invalid proof
and import-context controls. Preview 1's clean exported tree passed 232 tests
(225 passed, seven skips). Final export validation is recorded separately.
Exact planner command: the `python3 -m unittest -v ...` run line in
`.github/workflows/stage1-fixtures.yml`, using Python 3.13 with external TMPDIR,
no LEAN_PATH/PYTHONPATH or STAGE 1/STAGE 2 native flags. Native maintenance command:
`python3.13 -B -m unittest -v stage 1.test_archive_tiers stage 1.test_archive_profile
stage 1.test_archive_build_pool stage 1.test_archive_service`, using the pinned
4.33.1 toolchain, external guard environment and STAGE1_TEST_ARCHIVE_NATIVE=1.
All command arrays and logs are retained externally. Hosted workflows were not
triggered; no merges, paid services or public release were used.

## Block-end observation, 23:28 UTC

A005 gated and locally published at rebuilt-kernel. Baseline coverage 7792/146,440. Host free space 130064523264 internal / 334900793344 external bytes. These are the last service/job observations in this block; later service progress is not assumed.

The benchmark JSON `switch_admitted` flag denotes the cohort-only threshold; the separate whole-service applicability decision rejects rollout. The persistent baseline and A005 services remain enabled; B is disabled, and profiling is finished. Resume/status/stop commands are at the top. The milestone heartbeat is paused after closing this block; launchd is not paused. The refreshed export is generated from the measured-table source commit at this checkpoint, with baseline coverage captured once at 2026-12-09T23:28:12.005614+00:00. Its scan and clean-environment receipts are appended after generation; those receipt-only commits do not alter the measured source tree.

A005's candidate target audit completed successfully in 5602.52 seconds. Baseline audit reuse, all 93 rebuilt replay receipts, exact source/inventory checks, axiom audit and exact target-statement comparison passed before local publication. Actual compiled-record reduction: 919. The prior point publication estimates were superseded by this completed gate receipt. The refreshed source below corrects the external minimum from the final service sample; all floors remained above their limits.

## Final export receipt

The final local export is `rh-archive-1212/release-preview5`, from source
`e0dab54a469f5cd978f80928a6f3664a60dc51aa`; export commit `361475ceef989d9ef4f117ae585c861255530040`.
It contains the passed A005 table and 7,792/146,440 replay coverage observed at
23:28 UTC. Scan: zero residual findings; five size flags, all text/compressed
text, no binaries. Clean-environment checks: 233 tests, 226 passed, seven native
skips. One fresh commit, zero remotes, unpushed. Export wall 188.54
seconds; self peak RSS 2930327552 bytes.

After final export/checks, host free space was 130006667264 internal /
334419001344 external bytes. These receipt-only final observations postdate
the exported source tree. Earlier preview 3 failed before creating a tree due
to a missing progress file; preview 4 was stopped as superseded while correcting
resource metadata. Their logs and partial scratch remain; no evidence was erased.
The final validated artifact is preview 5. No export or release was pushed.
