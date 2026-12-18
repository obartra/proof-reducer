# RH archive throughput correction

```sh
S="$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v8/rh-service"
[ -x "$S" ] || S="$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v7/rh-service"
[ -x "$S" ] || S="$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v6/rh-service"
[ -x "$S" ] || S="$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v5/rh-service"
[ -x "$S" ] || S="$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v4/rh-service"
"$S" status replay
"$S" stop replay
"$S" status component
"$S" stop component
"$S" status class-b
"$S" stop class-b
"$S" status all
"$S" stop all
# Emergency unload, including when the external drive is absent:
launchctl bootout "gui/$(id -u)/org.proofreducer.rharchive"
```

Block in progress. Requested filename is 2026-12-11; actual block starts
2026-12-09 08:02:11 UTC (09:02 Madrid), with an eight-hour deadline 16:02:11 UTC.
Draft [PR #19](https://github.com/obartra/proof-reducer-dev/pull/19), source branch
`dev/stage1-rh-throughput`, stacks on #18 head
`87d8288b`. Runtime-v8 is active after a completed transaction boundary;
A005 and baseline replay continue. B's corrected canary is aborted and disabled.
No compiler unit was interrupted for the upgrade. No release publication, merge,
hosted CI, paid service or internal erase is authorized by this work. Local gated
result publication of A005 is explicitly requested and remains pending.

## Throughput diagnosis

The old active policy allowed **one total worker**. A candidate occupied it,
so replay received zero. The idle/night policy allowed four, but its candidate
reservation was `min(28 GiB, 8 GiB + import_count * 180000)`; audit/emit/unknown
phases reserved 28 GiB unconditionally. Its replay calculation was
`floor((29.5 GiB - candidate_reserve) / 7.25 GiB)`, bounded by remaining slots.
A 28 GiB reservation therefore assigned replay zero even under a four-worker
policy. This was a scheduling defect, not proof that the host lacked memory.
One global candidate variable also serialized disjoint jobs. B's `after:
component` dependency then blocked its entire pipeline until A005 publication.

Historical decisions are recoverable from hourly snapshots, per-transaction
receipts and stop events, not fifteen-second samples. Exact transitions between
hourly samples cannot be inferred. The curated timeline preserves those limits.

| Observed UTC interval/checkpoint | Policy /HID | Component | Replay | Why |
|---|---|---|---|---|
| Dec 8 17:07–18:43 | active; HID <600 s at samples |81/93; install/admission/controlled policy replacement|0|metadata timeout/admission; old Background profile; then active slot|
| Dec 8 19:43–22:43 |active; HID <600 s at samples|82→86/93, one worker|0, 5,763 receipts|one total active slot|
| Dec 8 23:43–Dec 9 03:44 |idle/night: 4; HID 2,741→17,156 s|87→92/93, one worker|0, 5,763 receipts|large-context blanket reservation|
| Dec 9 00:47:52 heartbeat pause |automation only|continued|continued service|milestone automation paused; launchd/control not stopped|
| Dec 9 04:44 |night: 4; HID 20,769 s|93/93, rebuilt replay|2;5,923 receipts|smaller current-context reservation left slots|
| Dec 9 05:44 |night: 4; HID 24,374 s|rebuilt replay|1;6,154 receipts|context reservation reduced replay|
| Dec 9 06:44 |night: 4; HID 27,980 s|rebuilt replay|2;6,366 receipts|context reservation left slots|
| Dec 9 07:44–08:02 |active after 08:00 Madrid; HID <1 s|93/93;81/93 rebuilt replays at block start|0;6,532 receipts|one total active slot again|

The heartbeat pause did not stop the persistent service: later source/replay
checkpoints and hourly snapshots demonstrate continued work. Prior block source
throughput was seven completions over 7.91 wall hours, approximately 0.89 modules/h;
those were large import-context source compilations. The replay's zero progress
last block was real. Between closeout and this block, 769 replay receipts were
added; this is not attributed to the new fix.

## Fix and independent canary

v5 reserves replay capacity first: one active worker, two idle/night workers.
Maximum total Lean workers are three active /four idle/night; with no candidate,
replay uses one active /four idle. Time policy is explicitly Europe/Madrid.
Every 15 seconds, `scheduler-decisions.jsonl` records HIDIdleTime, local time,
active/HID-idle/night reason, requested and observed replay workers, candidate
assignments and wait reasons. HID and overnight boundary
regressions are checked. Real post-install observations and the one-hour rates
are added at scheduled milestones.

Independent candidate processes have separate workspace and record locks; no
candidate-first global queue. Source build, stock replay and target-audit memory
reservations are separate. Candidate work yields first near 32.5 GiB aggregate.
An independent half-second RSS watchdog stops owned descendant process groups at
34 GiB, below the 36 GiB hard cap, even when volume metadata calls stall. Explicit stop, resource
hold and volume loss override replay's minimum for safety and are logged. Floors
remain 15 GB internal / 60 GB external plus 11 GB stop reserves. The exact gates are
unchanged.

B's 32 canary rebuild modules have **zero** overlap with A005's 93. The complete
plans share 79 rebuilt module names and one edited source module name, but all
those files live in separate APFS clone workspaces. Direct Lean writes its
outputs and temporary setup to its own workspace/records; the retained baseline,
toolchain and dependency artifacts are read-only inputs. No B proof/build depends
on A005's workspace or publication. The common current-result alias is the only
shared write and is serialized only during publication. The obsolete whole-job
`after` dependency is removed in v5. A005's lifetime transaction lock and each
job's source/output hashes remain mandatory. B's >1% canary/window source-failure
abort rule is unchanged; no bisection. No larger successor is scheduled.

## Tiered savings

Cumulative against the pinned RH baseline; rows are not additive. Source build
and replay checkpoint progress are not gated savings.

| Result | Tier | Modules removed | Net code lines | LeanLean tokens | Compiled records removed |
|---|---|---:|---:|---:|---:|
| Accepted |kernel|0|0|0|0|
| Prior A002 |rebuilt-kernel|5|236|3,779|45|
| A005, gates pending |projected|71|4,534|74,838|not measured|
| B800, canary rejected |projected, not accepted|7,815|472,856|7,702,676|not measured|

At block start A005 has 93/93 source builds and 81/93 rebuilt replay receipts;
build, source-plan and compiled inventory phases are complete. Target axiom/
statement audit and the remaining replay/publication checks are still pending.
Baseline owner coverage is 6,532/146,440. No new accepted result is claimed.

## Internal-write check

Completed at 08:05:56 UTC, within the fifteen-minute limit. Three owned project
coordinators were checked. TMPDIR, XDG_CACHE_HOME, LAKE_CACHE_DIR, LEAN_SYSROOT,
stream cache, log files, scratch, build pending directories and checkpoint DBs
all point at ProofReducer. All observed writable regular paths are external.
Lean children inherit these environments; direct pinned compiler paths avoid
elan downloads. PYTHONDONTWRITEBYTECODE=1 avoids bytecode in source checkouts.
Only the small launchd bootstrap/config/wrapper and source Git worktree are
internal; there is no project-output fallback. No other writers were investigated
and nothing was erased. Evidence records the exact environment/path checks.

## Resources, checks and ETAs

Start free space: 143,797,850,112 internal / 343,535,386,624 external bytes.
The 08:05 disk audit records 143,510,855,680 / 343,535,382,528 bytes. Earlier v4
peak 20,690,403,328 bytes spans the previous service epoch, not this block alone.
v5 peak and block minima are recorded separately at milestones.

Local pure matrix: 210 tests, 204 passed and six native-only skips.
Regression coverage includes replay reservation, two independent candidates,
actual supervisor launch of both jobs plus replay, shared-alias serialization,
HID/night decisions, memory priority and the 9.255 GB disk-floor breach.
Native gate checks run at the upgrade boundary while compiler services are
stopped. Hosted workflows remain manual and disabled; no hosted CI is run.
Exact commands and native results are recorded below at the install milestone.

Replay, A005 publication, B canary and full B800 ETAs will use at least one hour
of the corrected service. The old ETA excluded candidate contention and is
withdrawn as a calendar forecast. The B800 frozen 5.95 one-worker-day estimate
is admission planning, not a measurement under the new scheduler. Gate completion
and any resource holds are included in the final estimates with their limits.

Status: `${RUN_VOLUME}/stage1-runs/rh-archive-1210/status.json`.
Block records: `${RUN_VOLUME}/stage1-runs/rh-archive-1211`.
Scheduled model checks: 09:45,11:45,13:45 and 15:45 UTC; services write their own
status/decision files between checks. No model polling loop. Persistent services
remain running after this block unless a safety/semantic stop occurs.

## Upgrade and local reproduction

Queued 08:20:27 UTC. Frozen runtime source is
`cf9bd0922ec21d2720bc2f115e92d956e4b73a77` and per-file SHA-256 hashes;
no frozen runtime is edited. The upgrade waits for the current A005 replay
transaction to finish. Its temporary maintenance dependency and replay drain
are recorded, then the new scheduler and independent B config are installed.
This temporary pause is not a normal post-fix allocation policy. Progress:
`rh-archive-1210/upgrade-v5-progress.json`; log:
`rh-archive-1211/logs/upgrade-v5.log`. No baseline rebuild is performed.

```sh
cd ${HOME}/repos/proof-reducer-stage1-rh-throughput
D=${RUN_VOLUME}/stage1-runs/rh-archive-1211
env -u STAGE1_EXTERNAL_VOLUME -u STAGE1_EXTERNAL_UUID \
 -u STAGE1_EXTERNAL_FAILURE_MARKER -u STAGE1_TEST_ARCHIVE_NATIVE \
 -u LEAN_PATH -u PYTHONPATH TMPDIR="$D/tmp" PYTHONDONTWRITEBYTECODE=1 \
 /opt/homebrew/bin/python3.13 -B -m unittest -v \
 stage1.fixture.PlannerFixtures stage1.test_mechanics stage1.test_sweep \
 stage1.test_references stage1.test_reference_explain stage1.test_export_capture \
 stage1.test_expected_inventory stage1.test_archive stage1.test_archive_modules \
 stage1.test_archive_cut stage1.test_archive_tiers stage1.test_archive_service \
 stage1.test_release_export stage2.test_measure stage2.test_folding \
 stage2.test_costs stage2.test_scheduling stage2.test_external
# Serialized native maintenance controls, run by the upgrade helper only:
# STAGE1_TEST_ARCHIVE_NATIVE=1 /opt/homebrew/bin/python3.13 -B \
#   -m unittest -v stage1.test_archive_tiers
```

Pure full-matrix log: `local-checks/pre-v5-planner-ready.log` (210 tests,
204 passed /six native skips, 1.319 s). After the receipt-name-only correction,
the 18 service regressions also pass. Exact native environment is the v5 service
config; its maintenance receipt records argv, wall time and log SHA-256. Do not
start another native check outside the scheduler while project jobs are live.

## 09:45 UTC milestone (observed 09:47)

Upgrade v5 completed 08:44:10 UTC without interrupting a compiler unit. Native
maintenance controls pass 15/15 (8.142 s test time, 8.290 s helper wall). Runtime
identity SHA-256 is `61456f19fc59764aaf7962ff956bebb2866a476400c2c1176c7716939d917297`.
The first immutable epoch snapshot has A005 at 83/93 rebuilt replays and baseline
6,532/146,440. Thus two A005 replays completed during the checkpoint wait before
v5, and one completed during the measured v5 interval. All 93 source builds
predate this interval.

Measurement 08:44:10.502–09:47:12.931 UTC: **3,782.430 wall seconds**, exceeding
one hour. Startup validation and scheduling costs are included in the completed
counter rates below; in-flight modules are not counted as completed.

| Job /phase | Before | After | Completed | Modules/hour over 63.040 min |
|---|---:|---:|---:|---:|
| Baseline stock replay |6,532|6,676|144|137.055|
| A005 rebuilt stock replay |83|84|1|0.952|
| A005 source build |93|93|0|0 (already complete)|
| B800 source build |0|0|0|0 accepted; one failed attempt|

The exact measurement window has 248 retained 15 s samples, with four-worker idle policy throughout; HIDIdleTime
ranges 1,568–5,351 s. In 66 samples, **two baseline +one A005 +one B800 workers
actually run**, demonstrating four running workers. Three startup samples have
replay assigned two but still validating checkpoint inputs;179 samples after
B's abort have two replay +one A005. Baseline is never assigned zero by candidate
reservations. No RSS/free-space safety hold is reported. v5 did not return the
freed fourth slot after B stopped; a bounded v6 correction below addresses that.

### B800 canary rejection

The first attempted source module was
`Development.AbelianVarietyTheory.Proofs.DivisorProofs.MuPowLambdaProductCoeffMuVariablePencilEmbedding`.
At 09:01:34.979 UTC it failed at line 29:2:
`Unknown identifier GlobalTheory.psco_t_core`. The retained source command
`GlobalTheory.PsCo.Pc1.A.core` uses that name as a direct term alias. Its source
owner is the deleted outside-cone module
`Development.AbelianVarietyTheory.Proofs.DivisorProofs.PscoTCore`, theorem at
source line 8. The source theorem has no registration declaration that the
registration-only preflight would retain. Replacing its import by its surviving
import frontier preserves other imports, but does not preserve this source name.
This is an elaboration dependency of surviving source, beyond target proof-owner
reachability. The exact owner source SHA and failure receipt/log are curated.

One failure out of one observed canary module is 100%, exceeding 1%. The plan
**aborted immediately without bisection**; it is disabled and is not restarted.
There are zero successful B source rebuilds and zero accepted B savings. No
kernel or statement failure occurred: that gate was never reached. Compiler
attempt wall 235.851 s, peak 5,452,365,824 bytes. Clone/prepare/attempt together took
about 17.4 min. A successor would need source-reference retention or an import
repair plan, not a blind retry. No successor is started in this block.

| ETA at this checkpoint | Conditional estimate /result |
|---|---|
| Baseline completion |42.49 days remaining at 137.055/h;2027-01-20 21:33 UTC if this two-worker idle rate and module cost persist|
| A005 publication |Nine rebuilt replays remain; one-completion window projects 9.46 h replay plus target audit/publication, approximately 19:43 UTC today; low confidence, right-censored current module and varying contexts|
| B canary |Result already failed 09:01:34.979 UTC, not pending|
| Full B800 |No ETA: aborted plan; prior 5.95-day admission estimate is not an execution forecast|

The replay status's inherited historical idle mix gave a different capacity ETA;
that is not the measured-window forecast above. Future context sizes, active
periods and additional worker allocation can change both figures. v6 starts a
new allocation mix and derives its status ETA from observed current-epoch replay
worker time, only after an hour. No calendar date is a completion guarantee.

Snapshot free 144,136,290,304 internal / 342,091,354,112 external bytes. v5 recorded
minima 142,917,373,952 / 342,091,354,112 bytes; owned RSS peak 17,692,278,784 bytes
(16.48 GiB). These are v5-epoch samples, not the earlier v4 lifetime maximum.
No erases, hosted CI, merges or release publication occurred.

### v6 spare-slot and maintenance correction

With B aborted, the fourth idle slot can serve baseline replay when A005's
memory reserve permits it. v6 reserves the same one/two minimum, adds a third
idle baseline worker with one suitably small candidate, and drops back to two
for a large audit/replay context. With no candidate it permits four. Tests cover
the freed slot and the high-context fallback. The upgrade also keeps replay
running while waiting for the current A005 transaction; replay is drained only
at the replacement boundary, followed by serialized native maintenance checks.
This avoids a long maintenance-induced replay pause. B remains disabled and
its aborted plan stays unchanged. Frozen v5 is retained; v6 is a new runtime.

v6 was queued 09:57:30 UTC, source
`4f039d7d56a373e563f2b23a39635d46cecee77d`.
Its native maintenance receipt will be checked at 11:45. New local matrix 213
tests: 207 passed /six native-only skips, 1.411 s; log
`rh-archive-1211/local-checks/pre-v6-ready.log`. No further job inspection is
scheduled before 11:45. The status wrapper above chooses v6 when available,
otherwise the installed earlier epoch. B remains failed/disabled throughout.

Decision-evidence correction: the initial trace read included samples just after
the saved rate endpoint. `0945-windowed-decisions.json` binds the trace restricted
to the exact rate interval; the original readout is preserved. Rates and the 66
four-running-worker samples are unchanged.


## Mid-block source-reference correction (10:12–10:32 UTC)

### Exact B800 failure mechanism

The failed retained caller is
`Development.AbelianVarietyTheory.Proofs.DivisorProofs.MuPowLambdaProductCoeffMuVariablePencilEmbedding`.
Its theorem `GlobalTheory.PsCo.Pc1.A.core` has the direct proof term
`GlobalTheory.psco_t_core`. The `.ilean` constant reference identifies owner
`Development.AbelianVarietyTheory.Proofs.DivisorProofs.PscoTCore`, with usage
`[27,2,27,26]` (zero based; baseline line 28, rewritten candidate line 29).
The frozen compiled declaration's dependency list also contains
`["GlobalTheory","psco_t_core"]`. Neither caller declaration nor referenced
helper belongs to the frozen target-declaration frontier.

Thus this counterexample is **not a source-only tactic hint erased from the
compiled term**. It is a source and compiled dependency of a retained command
outside the target cone. Keeping a module retains its other commands, which must
still elaborate. Restricting dependency retention to the target proof terms
missed that obligation. The requested `.ilean` closure fixes this case and also
protects tactic, attribute and elaboration references present in that metadata.
Evidence: `b800-compiled-counterexample.json` and the preserved failed log.
No kernel or exact-statement gate failed; the source build failed before them.

### Source-reference closure, without elaboration

`stage1.archive_source_refs` reads all 175,187 root `.ilean` files. Every file is
SHA-256 checked against the immutable native-copy manifest; all 175,187 match,
with zero missing/invalid metadata. It uses the same `c.m`/`c.n` constant identity
and usage records as Stage 1's declaration reference graph. For each proposed
cut, seed all surviving modules, follow references to declarations' modules,
and repeat to a fixpoint. References from another module in the deletion set do
not alone prevent deletion. Cycles disconnected from surviving source remain
eligible. Unknown metadata would conservatively protect its import dependencies.
No source, baseline, compiled cone or compiled project was rebuilt or edited by
the measurement. The graph and per-cut lists stay on the drive, with hashes in
`source-reference-large-evidence.json`.

| Cut / scope | Old modules | Corrected modules | Old lines | Corrected lines | Old tokens | Corrected tokens |
|---|---:|---:|---:|---:|---:|---:|
| Outside target cone, potential deletion payload |28,747|17,777|2,076,967|1,271,622|32,090,271|19,809,807|
| Class A, independently closed cut, payload |20,405|11,337|1,509,717|784,029|23,497,628|12,582,574|
| B800 payload |7,815|7,389|490,413|473,017|7,702,676|7,455,174|
| B800 net, after import-header edits |7,815|7,389|472,856|464,981|7,702,676|7,455,174|
| A005 net |71|71|4,534|4,534|74,838|74,838|

The raw proof-only outside-cone measurement remains 28,747 modules. Source
closure retains 10,970 of them, adding 805,345 lines / 12,280,464 tokens to the
source-aware retained set. Its retained module total is 157,410. Class A alone
retains 9,068 previously proposed modules. B800 retains 426, including PscoTCore.
A005 has zero unsafe removed modules; its plan hash is bound to the passed
source-reference admission receipt, which is now required before publication.
The rows are separate proposed cuts with different retained seeds, not additive.

The former **13.53% archive-token deletion projection is superseded** by an
**8.35% source-reference-safe upper bound** (19,809,807 / 237,123,043 tokens),
before registration preservation, rebuild/gate failures or import-header costs.
Both are projected; neither is accepted savings. Existing historical tables are
retained as measurements of their original proof-only policy.

### Corrected B canary admission

The corrected plan removes 7,389 modules, 464,981 net lines and 7,455,174 tokens
(**3.144%** of archive tokens), above the requested 1% minimum. It edits 301 import
headers, preserving retained command bodies, and rebuilds 1,035 modules. Model:
52,662 source worker-seconds +307,538 kernel worker-seconds +4,600 finalization
seconds =364,800 seconds (**4.22 one-worker days**); memory-adjusted ideal idle
capacity estimate 252,274 seconds (**2.92 days**). These remain model estimates,
not a flat extrapolation from the low-fan-out canary. The ten-day admission is
rechecked against observed source and kernel cost as work progresses.

New plan SHA-256:
`fc942ea0bd8f73319a71f27715a66e23084230b6b170a2e08a040dc3e7322e88`.
New workspace/records: `rh-archive-1211/candidates/B800-source-safe/`.
The first 21 rebuilt modules are the canary; later windows contain 52 modules.
Strictly more than 1% source/elaboration failures abort immediately without
bisection. The failed old plan is never restarted. A one-shot guarded service
arms the corrected queue only after the failed workspace erase completes and
runtime-v7 is installed. Local rebuilt-kernel publication is conditional on all
unchanged mandatory gates and the new source-reference admission.

Standing cleanup applied to the stopped unpublished B800 workspace only:
`rh-archive-1210/candidates/B800-registration-safe/work`. Current links and
protected baseline/publication paths were checked; records are retained.
External free 340,206,170,112 →340,564,914,176 bytes: **358,744,064 bytes gained**.
Internal free 144,808,308,736 →144,780,959,744 bytes; no internal erase. APFS clone
sharing explains why the real gain is much smaller than the workspace's logical
size. The before/after receipt is retained on the drive.

### Vnode exhaustion and recovery

At 10:08:47 UTC the kernel logged `vnode: table is full`:263,168 desired,
263,168 allocated, zero free/dead/async/rage, followed by APFS vnode creation
failures on both internal and external volumes. Baseline replay stopped at
6,737/146,440; its Python file-existence test raised errno 23. A005 then reported
an object file as absent and stopped at 85/93 rebuilt receipts. The named object
exists and its SHA-256 matches the baseline; the replayed module also still
matches its launch-bound compiled hash. This is a resource failure, not a kernel
rejection or a missing/deleted candidate artifact. Original failures and stdout
remain preserved in the records; no failed receipt was converted into a pass.

The maintainer raised `kern.maxvnodes` to 524,288; the value was independently checked.
Runtime-v7 (source 547c12a) adds vnode admission based on available reusable plus
unallocated capacity, a 30,000-entry margin and per-candidate import-context
reserve. The independent watchdog stops candidate work below 20,000 available
entries and replay below 10,000. Disk and 36 GiB RSS rules are unchanged.
A005's failed transaction was reset only after the exact resource cause and
unchanged inputs were verified; it must obtain a fresh successful receipt.
Runtime-v7 installed at 10:23:27 UTC, interrupting zero builds. The service
resumes baseline and A005 checkpoints, and protects publication with the
hash-bound source-reference check. The administrator vnode setting is not
claimed to persist after reboot; the runtime guard measures actual capacity.

### Replay rate and blended ETA correction

The 137.055 modules/hour window was **entirely HID-idle**, with two baseline
workers, not active use or four replay workers. In the later logged interval
08:44:10–10:10:48, sampled idle time is 4,531.027 s and active time 611.667 s:
88.106% idle, 11.894% active (sampling gaps capped at 30 s; upgrade/outage gaps are
not inferred). With the measured 51.887 worker-seconds/module, an eventual solo
replay policy of four idle /one active worker gives **252.77 modules/hour blended**
and **277.53 modules/hour idle-only**. For 139,703 remaining modules, the blended
capacity estimate is 23.03 days. This is a conditional capacity estimate, not the
calendar ETA while A005 and B share workers. The actual current-epoch delivered
worker mix will be reported after its scheduled one-hour measurement.

Why below 700/h: the measured window delivered two replay workers, and per-worker
cost was 51.887 s versus 19.395 s in the prior four-worker replay-only production
sample. Module context size did **not** explain the difference: old sample median
10,501 imports, v5 median 10,503, v6 median 10,500. The live service also had a
157,676-import candidate mapping another APFS clone, and reached the proven
vnode exhaustion above. A five-second baseline stack sample after recovery
finds 4,011/4,097 samples on the computing thread at the import-finalization
constant loop (`Lean_finalizeImport`), rather than blocked disk reads. Fresh
import environment construction dominates that sample before kernel replay;
concurrent candidate CPU/memory work and the smaller four-module chunks are
additional differences from the old sixteen-module replay-only run. This sample
does not quantify each contention contribution. A61-minute sidecar profile now
records owned process CPU, vnode recycling, delivered workers and completed
modules; it will be read once at 11:45, with an updated measured blend. No kernel
checker or proof-validation path was changed for throughput.

Local pure matrix: 219 tests, 213 passed and six native-only skips, 1.229 s.
New tests cover source-reference chains/cycles, direct-term references,
metadata identity, publication plan binding and the exhausted vnode admission.
Runtime-v7's serialized native maintenance result and the corrected canary
result will be recorded at the next scheduled checkpoint. No hosted workflow
was triggered. Existing baseline/published/current results remain protected.


## Scheduled checkpoint: 11:45 UTC (observed 11:48:53)

### New B canary result: aborted; no further successor

The source-constant-corrected B plan failed its first rebuilt module,
`Development.AbelianVarietyTheory.Proofs.DivisorProofs.ExistsFiniteClassesModuloInvolutionNorms`,
at 10:46:39 UTC. Exact failure:

```text
src/Development/AbelianVarietyTheory/Proofs/DivisorProofs/ExistsFiniteClassesModuloInvolutionNorms.lean:4:58: error: unknown namespace `GlobalTheory.LocalDivisor`
```

The baseline source explicitly opens that namespace. The only root module
with compiled declarations under `GlobalTheory.LocalDivisor` is
`Development.AbelianVarietyTheory.Proofs.DivisorProofs.OrdNonnegOfIsIntegral`,
which this plan deletes. The caller's `.ilean` has **no reference entry** for
`GlobalTheory.LocalDivisor`. Namespace opens are not constant-reference records.
This is a demonstrated limit of `.ilean` constant-reference closure, independent
of the first B attempt's direct proof-term reference. The surviving command body
was not edited. Source compilation failed before inventory/kernel/target gates;
there is no kernel or exact-statement failure.

One failed attempt /one observed =100%, above the unchanged 1% abort threshold.
The service disabled B without bisection. Source build 416.974 s, peak RSS
3,986,849,792 bytes, zero accepted rebuilds or removals. The failed workspace and
all records are retained for this diagnosis; no successor is queued, so the
standing erase-before-next-attempt condition has not been reached. Evidence:
`source-safe-b-canary-failure.log`, its receipt, and
`source-safe-b-namespace-failure.json`. No automatic third attempt is authorized.
The 4.22-day estimate is withdrawn as an execution forecast for this rejected
plan. B's 7,389 modules / 7,455,174 tokens remain a **rejected candidate projection**.
The 8.35% overall bound is a constant-reference upper bound, not an elaboration-
safe deletion claim; namespace and other non-constant source dependencies can
reduce it further. Real/accepted B savings remain zero.

### Completed 61-minute throughput measurement

The sidecar captured 242 samples. Status endpoints 10:24:59.675–11:25:59.310
span 3,659.609 seconds. Every sample is active-user policy. Three initial samples
show replay startup (zero workers);239 show one baseline worker. This is a
measured active hour, unlike the earlier all-idle137.055/h window.

| Job / checkpoint type | Before | After | Completed | Per wall hour |
|---|---:|---:|---:|---:|
| Baseline kernel modules |6,737|6,761|24|23.609|
| A005 source modules |93|93|0|0|
| A005 rebuilt kernel receipts |85|85|0|0|
| Corrected B successful source modules |0|0|0|0; one attempt failed|

At 11:48:53 the baseline is 6,769/146,440; A005 remains 85/93, with one active
stock replay. The new epoch has no idle-only hour. The previous observed idle
rate remains 137.055/h with two replay workers;277.53/h is only its extrapolated
four-worker capacity, not a new measured four-worker rate.

Owned Lean CPU averages 45.46% of one core across the profile's concurrent Lean
processes; this is not four cores of compute. Vnode availability stayed at least
109,778 entries, so the new guard did not account for the low throughput.
All workers retain default I/O policy, nice 0 /priority 20 at the stack sample.
The active policy is correctly assigning one baseline worker; this new window
provides no evidence of an idle-detection failure.

Two bounded five-second stack samples explain the current work:

- Baseline computing thread: 2,075/3,511 samples in `mmap`,662 in `read`,314 in
  `open` (86.9% combined), while importing compiled data.
- A005 computing thread: 4,145/4,145 samples in `lean_dec_ref_cold`, under
  `lean_environment_free_regions` in the unmodified stock replay call. This is
  region cleanup; the function has not returned, so no successful receipt is
  issued early.

A005's mapped-file region is 84.1 GiB across 200,975 mappings; mapped resident data
was 5.4 GiB in the first VM sample, with 2.6 GiB of kernel page tables and 1.8 GiB total
swapped VM. Its current import context is 157,676 modules; all eight remaining
contexts are 157,676–186,200. Virtual mapping size is not RSS. Global swap used
7,974.88 MiB; a bounded VM sample showed 3,292–4,681 file page-ins/second at 16 KiB
per page (51–73 MiB/s), with essentially no new swap-ins/outs during that sample.
No other process or writer was inspected. The current slowdown is import/file-
mapping and stock region-cleanup work on data larger than RAM, alongside the
active-user worker limit. The earlier CPU sample instead caught import constant
merging; neither single stack sample represents an entire run's time split.

To avoid repeatedly exhausting a three-hour cap on later large modules, source
`48b4db5` permits a validated replay-step budget up to 11 h within the 12 h service
transaction. A005 is configured for 10 h. Runtime-v8 is queued at the current
transaction boundary, leaving baseline replay running while it waits. The
current call retains its original three-hour limit (13:23:59 UTC) and is not
interrupted or modified. Subsequent calls use the longer budget; all stock kernel,
source/inventory, axiom and statement gates, RSS and disk checks are unchanged.
A005's source-reference gate passes and all 93 affected source modules already
built, including the modules whose import closures changed. Publication remains
blocked on the remaining stock replay receipts and target gates.

### Updated conditional ETAs and resources

Logged decisions 08:44:10–11:48:53 contain 1.259 idle hours and 1.598 active hours,
covering 92.78% of that span after capping gaps at 30 s. Idle fraction 44.07%.
Combining measured 23.609/h active with the extrapolated 277.53/h four-worker idle
capacity gives 135.50/h blended: **2027-01-21 10:35 UTC** for 139,671 remaining.
Repeating the observed gap fraction moves that scenario to
**2027-01-24 18:48 UTC** (125.72/h). Staying in the new active-hour regime alone
projects2027-08-12 23:48 UTC. These scenarios exclude future context growth and
changes in candidate/page-cache contention. There is no newly measured idle-only
v7 rate; the 700/h target is not attained or claimed.

| Item | ETA / result at this checkpoint |
|---|---|
| Baseline completion |Conditional blended scenarios above; no calendar commitment|
| A005 publication |No defensible point ETA: zero receipts in the measured hour, current stock cleanup right-censored; seven more large-context calls plus target audit after it returns|
| Corrected B canary |Aborted 10:46:39 UTC on namespace-only dependency|
| Full B800 |Not scheduled; rejected plan has no execution ETA|

Accepted savings remain zero. Protected A002 remains rebuilt-kernel:
5 modules / 236 lines / 3,779 tokens / 45 records. A005's 71 modules / 4,534 net lines
/74,838 tokens remain projected, pending gates. No new result was published.

Snapshot free 135,125,614,592 internal / 338,890,375,168 external bytes. v7 sampled
minima 133,138,575,360 / 338,890,375,168; peak owned RSS 11,151,032,320 bytes
(10.39 GiB). The 15/60 GB floors and 11 GB stop reserves remain satisfied. No erase
occurred at this checkpoint. Serialized v7 native checks: 15/15 passed,
26.833 s receipt wall time. New local matrix 220 tests: 214 passed /six native-only
skips, 1.367 s. Hosted CI was not run. Next scheduled check 13:45 UTC.


## Scheduled checkpoint: 13:45 UTC

Snapshot 13:45:23 UTC. No new failure is reported. A005 completed two more stock
kernel calls and is now **87/93 rebuilt replay receipts**, with 93/93 source
builds. `TemperedProductOfSquareIntegrable` returned successfully after
6,496.029 s (1 h 48m16 s), before its original three-hour cap; its peak RSS was
8,387,887,104 bytes. `TopMainZj` then passed in 5,154.713 s (1 h 25m55 s), peak
7,824,375,808 bytes. These are exit-zero receipts with stock completion markers,
not an early acceptance inferred from cleanup stacks. Input and checker hashes
remain bound to the existing plan. The active module is `VwinOfRow`.

Runtime-v8 installed at 12:13:33.912 UTC at that completed boundary, with zero
interrupted builds. It uses the configured ten-hour allowance for subsequent
stock replay calls, within the twelve-hour transaction. The baseline continued
while waiting and drained only for replacement/native checks. Serialized native
maintenance passed 15/15 in 5.294 s receipt wall time. The frozen source commit is
`48b4db5`; its runtime identity SHA-256 is
`ffecc2501a3885a1a58cd5bd3e4a7f37f0a84a61e70c42653692e29d5fa1a48b`.
The two convenience status links now point to replay-v8, after identity
validation; the publication alias was not changed.

| Progress since 11:48:53 | Before | After | Completed | Per wall hour |
|---|---:|---:|---:|---:|
| Baseline kernel modules |6,769|6,900|131|67.468|
| A005 source modules |93|93|0|0|
| A005 rebuilt kernel receipts |85|87|2|1.030|
| Corrected B successful rebuilds |0|0|0|0; remains aborted|

The fixed endpoints span 6,989.938 s (1 h 56m30 s). B remains disabled on its
namespace-only canary failure; no bisection, third attempt or new plan occurred.
A005 has six replay modules remaining, followed by its target axiom audit and
exact statement gate. Its source-constant reference admission still passes.
No new result is published: accepted savings 0; prior A002 remains rebuilt-kernel
5 modules / 236 lines / 3,779 tokens / 45 records; A005 remains projected 71 modules
/4,534 net lines / 74,838 tokens. Rejected B projections are not added to savings.

### Actual idle transition and ETA update

The decision journal records HIDIdleTime 611.873 s at 13:41:49 UTC, switching from
active to HID-idle policy. Requested replay workers changed 1→2, followed by two
observed workers. At 13:45, HIDIdleTime 825.839 s, the four-slot policy has two replay
workers and one candidate. A005's 168,617-import replay reservation prevents a
third replay worker under the aggregate memory model; the idle fourth slot is
not claimed as delivered work. There are 455 decision samples in the interval,
with 6,737.005 sampled active seconds and 213.965 idle seconds. No resource pause
or vnode/RSS stop is recorded. Vnode availability is 349,610 entries at snapshot.

The pure-active portion 11:48:53–13:41:49 contains 115 completed modules in
6,775.974 s: **61.098/h**, reconstructed from immutable checkpoint completion
times. Commits are at chunk boundaries, with carry-in/out uncertainty of at most
one chunk per worker. The new idle portion is only 3.57 min; it does not supply an
hour-long idle-only measurement. The previously measured all-idle window remains
137.055/h at two replay workers. A005's two large successful calls show that its
cleanup is finite, but its cost remains far above the small-module rate.

For the requested four-idle/one-active capacity scenario, current v8 measured
worker cost 54.675 s/module implies 263.376/h with four workers, **extrapolated**.
Logged decisions since 08:44 contain 3.469 active hours and 1.318 idle hours
(27.53% idle;95.36% of wall span covered after gap capping). The resulting
capacity blend is 120.232/h, projecting **2027-01-26 22:20 UTC**; repeating the
same gap fraction gives **2027-01-29 06:51 UTC**. The latest delivered 67.468/h
window alone projects2027-03-05 17:59 UTC. The live cumulative-allocation status
shows2027-03-07 06:15 UTC. These use different stated allocation windows; none
assumes that four replay workers run alongside the large candidate, or that
future import contexts and page-cache conditions remain constant. No measured
700/h idle result exists in the current shared run.

| Item | ETA / result at 13:45 |
|---|---|
| Baseline completion |Conditional capacity Jan 26–Jan 29; latest delivered-rate scenario Mar 5; future context/contention excluded|
| A005 local publication |Conditional 00:51–02:26 UTC Dec 10, using mean/slower time-per-import from the two new large calls, subtracting current elapsed and reserving 1,696 s for target audit; not a completion commitment|
| Corrected B canary |Aborted 10:46:39 UTC; unchanged|
| Full B800 |Not scheduled; rejected plan|

The A005 scenario includes all six pending contexts 168,617 / 162,299 / 186,187 /
186,192 / 186,198 / 186,200 and their mandatory replay. It is not a forecast made
from low-fan-out source builds. Services remain authorized beyond the model
block; pending gates are not converted into passes at the block deadline.

Free space 134,073,798,656 internal / 336,906,465,280 external bytes. v8 sampled
minima 133,212,659,712 / 336,906,285,056; peak owned RSS 16,188,866,560 bytes
(15.08 GiB). The preceding v7 minimum 133,138,575,360 internal remains retained in
evidence. Floors, shutdown reserves and 36 GiB RSS remain satisfied. No erase,
internal-write investigation, hosted CI or release publication at this check.
Local pure checks remain 220 tests / 214 passed /six native-only skips; no source
code changed after those checks. Next and final model checkpoint 15:45 UTC,
before the 16:02:11 block deadline; persistent services will remain running.


## Closeout at next-block handoff

The maintainer started the next block at 15:35:42 UTC; its start checkpoint was 15:36:24 UTC.
This closes the previous model block before the planned 15:45 check without
stopping the persistent services. Baseline replay is 7,244/146,440
(+712 from the 08:02 checkpoint); A005 is 89/93 rebuilt receipts, 93/93 source
builds, with four replay modules and target gates pending. Since 13:45,344
modules completed in 6661.110 s: 185.915/hour, with continuous
HID-idle policy and two baseline workers. A005 completed two more receipts.
Accepted savings remain 0; A002 remains rebuilt-kernel5modules/236 lines/3779 tokens;
A00571/4534netlines/74838 tokens remains projected. Both B attempts are rejected.

Final free 133,214,732,288 internal / 337,009,369,088 external bytes;
v8 peak 20,178,157,568 bytes (18.79 GiB), sampled
minimum 132,957,892,608 internal / 336,904,536,064 external. Vnode availability
207,192. No new failure, hosted CI, merge, release publishing or internal erase.
Source changes and local checks are recorded above; no checks repeated.

Prior block throughput fixes removed starvation and enabled real idle/active
allocations, but import/region-cleanup cost still prevents the early 740/h rate.
The next explicitly authorized block will profile and test batching, reprioritize
B after accounting for the demonstrated namespace failure, continue A005, and
prepare an unpushed release preview with the requested tier policy.
