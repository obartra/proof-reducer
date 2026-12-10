# RH archive: persistent replay, component retry and class B

```sh
# Baseline replay
"$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v4/rh-service" status replay
"$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v4/rh-service" stop replay
# Class B (bounded route queued after component)
"$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v4/rh-service" status class-b
"$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v4/rh-service" stop class-b
# Component retry shares this scheduler
"$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v4/rh-service" status component
# Stop the complete launchd agent, including while the drive is disconnected
launchctl bootout "gui/$(id -u)/org.proofreducer.rharchive"
```

Final block report. Filename follows the requested date. Actual block started
2026-12-08 16:51:44 UTC; final scheduled milestone is 2026-12-09 00:45 UTC,
inside the eight-hour deadline 00:51:44 UTC. This branch stacks on #17 head
`876ef9e38dc4d9708f1d66c13683a9af3148b088`. No merge, paid service, hosted CI
or internal payload erase. Persistent services are authorized to outlive the
block. Source changes and the release export remain separate from any merge.

## Tiered savings

Cumulative against the retained RH compiled baseline; rows are not additive.

| Result | Tier | Modules removed | Net code lines | LeanLean tokens | Compiled records removed |
|---|---|---:|---:|---:|---:|
| Accepted | kernel |0|0|0|0|
| Previously published A002 | rebuilt-kernel |5|236|3,779|45|
| Component retry A005, gate pending | projected |71|4,534|74,838|not measured|
| Bounded B800 route, gate pending | projected |7,815|472,856 net|7,702,676 net|not measured|
| Full class B route, not admitted | projected |22,269|1,491,661 payload|22,915,902 payload|not measured|

Full-route payload counts exclude import edits. The bounded route reports net savings including import edits.
Whole baseline: 175,187 root modules, 15,531,759 code lines, 237,123,043 tokens,
1,945,519 compiled record occurrences. Frozen proof-owner accounting remains
146,440 modules, 13,454,792 lines and 205,032,772 tokens.

## Persistent service

LaunchAgent `org.proofreducer.rharchive` is installed in the user domain. A small
internal bootstrap waits for the same external volume UUID and ownership, and
starts the caffeinated external scheduler after login/reconnect. It never
creates a missing mount directory or writes compiler/cache output internally.
The bootstrap and launchd configuration are the only new internal service files.
All detailed logs, receipts, caches and status files are on ProofReducer.

The combined policy is four Lean workers after HIDIdleTime reaches 600 seconds
or from 01:00 to 08:00 local, otherwise one. A component transaction occupies
one slot. Context-based memory reservations may reduce replay below this worker
allowance. Replay has a lifetime database-writer lock in addition to the shared
heavy-work lock. Worker reductions keep completed stock prefixes. Each source
build, rebuilt replay and target audit is a separate checkpointed transaction;
finalization remains scheduled after a reporting block ends.

The 15 GB internal and 60 GB external floors retain their 11 GB stop reserves.
The policy drains replay near 28 GiB, stops candidate work near 29 GiB and uses
a 32 GiB emergency threshold below the 36 GiB hard limit. Source/pin validation,
stock replay, axioms and exact target statements/owners are unchanged.
See [gate specification](STAGE1-ARCHIVE-GATE.md).

Starting replay coverage: 5,763 / 146,440 owner modules; 140,677 remain. The prior
four-worker measured rate is 4.848779 wall seconds/module, 25.409 GiB peak.
The initial status is paused while active-user component work owns the one slot.
ETA is conditional on observed idle/active mix, excludes future candidate
contention, and is not a bound for unmeasured larger import contexts.

Run root: `${RUN_VOLUME}/stage1-runs/rh-archive-1210`.
Replay database stays at `rh-archive-1207/checkpoints/kernel/kernel.sqlite3`.
Status is `rh-archive-1210/status.json`; hourly milestone snapshots and immutable
transaction/stop records are written by the service. Model checks are scheduled
at 18:45, 20:45, 22:45 and 00:45 UTC (19:45, 21:45, 23:45 and 01:45 Europe/Madrid). An early heartbeat was rescheduled without inspecting jobs; there is no continuous model polling.

### Startup and scheduling correction

The first launchd profile used `ProcessType=Background`. The local launchd
manual documents CPU and I/O throttling for that classification. A retained status records a metadata
query timing out after ten seconds; admission retries preceded the slow source
compiler process. No completed module checkpoint was lost. Slow compilation continued
under that profile. The replacement uses `Standard`, explicit default disk
policies, and the same worker/RSS/free-space limits. One additional incomplete
compiler unit was deliberately stopped to apply the policy; its sender, PID
and reason are recorded. The next process resumes at source checkpoint 81/93.
No unexplained SIGTERM is automatically treated as an ordinary retry.

The final bootstrap captures supervisor startup diagnostics in external logs;
launchd itself keeps `/dev/null` output paths so a disconnected drive never
creates an internal log fallback. Replay RSS backoff persists worker and chunk
reductions, including single-module chunks, rather than repeatedly launching
an oversized group. A single-module memory hold requires explicit resume.

## Component retry

Retained workspace: `rh-archive-1209/candidates/A005-source-restored/work`.
At block start 81/93 builds were checkpointed. It removes 24 components / 71 modules.
The remaining builds resume from verified output hashes. Every rebuilt module
then gets fresh stock replay, followed by source/inventory and target gates.
The unchanged baseline target audit may be reused from the protected A002
publication with raw output/hash/pin bindings; candidate target audit is fresh.
Result publication and the protected current alias move only after all checks pass.
No new baseline build is scheduled.

## Class B plan

The refined preflight retains 6,478 outside modules: 3,431 A and 3,047 B,
585,306 lines / 9,174,369 tokens. The frozen flags covered 6,456; a full
SHA-bound source rescan adds 22 conservative holds: eight exports, five
`run_cmd` files (BuildAid.D 1–D 5), four classes, three notation occurrences and
two deriving occurrences. These 22 additional module holds are conservative. `open scoped` uses
are distinguished from declarations of new scoped features. The initial overly
broad scope-use overlay is retained as superseded evidence; it was not run.

Every module declaring instances, syntax/macros/notation, attributes, simp sets
or initialization remains. The extra class/deriving/command-execution holds
protect registrations generated by commands. No declarations are moved.
Surviving import frontiers retain dependencies behind deleted bridges. Only
header bytes change; source-command bodies are byte-identical.

| Scope | Removed modules | Payload lines | LeanLean tokens |
|---|---:|---:|---:|
| Unflagged A |16,974|1,149,632|17,868,235|
| Unflagged B |5,295|342,029|5,047,667|
| Full route |22,269|1,491,661|22,915,902|

The full route edits 15,579 surviving import headers / 13,015 in cone, and
rebuilds 122,483 root modules / 116,314 in cone. Its complete lists are retained
in `class-b-plan-v4/`.

| Route | Rebuild occurrences | Ideal four-worker days | Memory-adjusted four-worker days |
|---|---:|---:|---:|
| All at once |122,483|63.020|117.960|
| Best 3-stage route |122,488|63.186|118.308|
| Best 4-stage route |122,494|63.301|118.605|
| Best 5-stage route |122,504|63.436|118.988|

“Best” is the exact dynamic-programming optimum over the recorded fan-out
prefix boundaries, not all partitions. Equal-size alternatives are also kept.
Estimates use 81 source-build receipts, prior replay throughput and whole-Main
measurements. They are estimates, not bounds; high-context extrapolation is
uncertain. Even the older flat estimate exceeds ten days for the complete
route. The complete route is not admitted.

### Recommended bounded route

The 800 lowest-fan-out eligible B modules release 7,015 A modules, retaining
the 58 previous unflagged A005 cuts. The candidate removes 7,815 modules and
472,856 net code lines / 7,702,676 net tokens after import edits. These are
**projected**, not accepted savings. It has 1,556 rebuilt modules.

| B800 estimate | Seconds | Days |
|---|---:|---:|
| Source build, one worker |69767.854|0.807|
| Fresh rebuilt replay, one worker |439508.242|5.087|
| Total, one active worker |513876.096|5.948|
| Ideal four-worker total |131919.024|1.527|
| Memory-adjusted four-worker total |334402.860|3.870|

The service uses one candidate transaction at a time; spare idle slots may
serve baseline replay. Its one-worker estimate is below ten days even with
no idle periods. No larger successor is scheduled. The next recorded 1,300-B
prefix exceeds the ten-day one-worker limit. 4,495 eligible B modules remain
outside this bounded plan.

The candidate restores six A005 modules because they contain protected
registrations: SmallClassNumbers.OnePoint; CongruenceGainBound.HitsOf;
CountableBasisPullback.CountableOfBasis; FrameTransport.FrameTransportOf;
NormTransitivityGroup.AddLeftInvariantVolumeSingle;
RamificationBound.AlgebraMapMemFil. Full names and hashes are in the recommendation. Seven unflagged prerequisites
of those surviving modules are retained as well; old cuts are passed through
the importer fixpoint instead of forced into the new plan. The initial
7,822-module proposal was superseded before emission; no workspace was created.
The retained A005 workspace remains protected pending publication; this is a separate
registration-preserving candidate cloned from the retained compiled baseline.
No baseline is rebuilt.

B800 waits for the component publication and a frozen-runtime upgrade at a
completed transaction boundary. Its canary is 32 dependency-ordered source
rebuilds; subsequent windows are 78 modules. >1% failures in the observed part
of either window aborts without bisection; any first-module failure stops
immediately. A passing canary allows the pre-approved remainder to proceed.
Measured costs refit time admission; a forecast beyond ten days pauses it.
Fresh rebuilt replay, source/inventory checks, axioms and exact statements
remain mandatory before publication.

Disk admission budgets 27,122,297,780 bytes for clone metadata, twice existing
rebuild outputs and an 8 GiB gate reserve. Observed free was 344,998,174,720
external / 158,806,790,144 internal bytes. The external 60 GB floor and 11 GB
shutdown reserve remain separate from that growth estimate. This measures
planned writes, not allocated-size usage or shared APFS blocks.

## Release preparation

`scripts/export_release.py` reads only the selected stack revision and allowlisted
paths, never another branch. It creates a new repository with one root commit,
an empty author email and no remotes. Apache 2.0 LICENSE comes from
[Apache's canonical text](https://www.apache.org/licenses/LICENSE-2.0.txt); NOTICE
records tool/vendor provenance and the treatment of sanitized evidence.
The generated README includes the Stage 1, final published Stage 2 and latest
archive tier tables. Compressed evidence is unpacked, scanned/redacted and
deterministically recompressed; original and exported hashes are both retained.
The first 210 MB scratch export has one root commit, no remotes, no omitted
files and zero residual scanner findings. Its first scanner flagged six
API-key-like substrings inside job identifiers, six prose authorization fields,
one synthetic credential field and one synthetic email. The job/approval
patterns were false positives; the final scanner distinguishes token boundaries
and credential fields. Two excluded-ref mentions and 457,118 personal-path
occurrences were replaced in that preview.

Five files exceed 5 MiB: one JSON cleanup ledger and four compressed JSON
evidence files (including one nested-gzip file); all decode as text, not
executable/binary payload. No large binary payload is bundled.

A complete pure check of the first sanitized tree found one safety-fixture
failure: replacing absolute volume constants with relative placeholders broke
alias detection. The exporter now converts executable Python location constants
to actual home/environment expressions; evidence uses placeholders. The second preview fixed absolute alias paths but its full check found an
embedded legacy log-path fixture failure. The exporter now rewrites embedded
Python location strings as executable home/environment expressions too;
a regression covers embedded receipts and f-strings. The third 5,842-file preview (source `632ccae`) passes the complete
206-test pure suite: 200 passed, six native-only skips. Its pattern scan has
zero residual findings. Redactions include 456,966 location occurrences,
165 portable Python location replacements, two excluded-ref mentions, one
synthetic credential field and one synthetic email. No actual credential was
identified. One fresh root commit, no remotes, no omitted files; 202.105 seconds,
1,919,991,808-byte exporter peak. A final snapshot from the block head is
prepared at closeout if new measurements change the tables. The failed preview and its records
are retained. No export is pushed or published.

## Local checks and resources

- Pure planner matrix: 206 tests collected, 200 passed, six native-only skips.
- Lean 4.33.1 native/archive controls: 20/20 passed (including the six native
  controls skipped by the pure run), 256.366 seconds.
- Hosted workflow remains manual-only; no dispatch, rerun or enable operation.
- 4.34.1 / 4.35.0 unchanged kernel matrices passed in #17; they are not claimed
  rerun in this block. Linux Bubblewrap/Comparator full tier is not run on this Mac.

| Checkpoint | Internal free bytes | External free bytes |
|---|---:|---:|
| Block start |161755811840|346280271872|
| Service installation |162544754688|345756209152|

Host changes include unrelated work; no internal payload is erased. Final
minimum free, peak RSS, tier labels, canary outcome and resume instructions are
updated at the scheduled milestones and final closeout.

## Scheduled milestone: 18:45 UTC

Checked at 18:46 UTC. The final v4 agent is installed with Standard/default I/O;
its 15 archive tier/native checks pass. The first replacement attempt waited
insufficiently for asynchronous launchd unload; the updater now waits for the
old agent to disappear before installing. Original configuration, failed-update
log, checks and all runtime epochs are retained. The pending v3 upgrade was
superseded; no compiler was interrupted by cancelling that update supervisor.

Component source builds remain 81/93; one normal-policy compiler transaction
is active. No new gate/publication is claimed. B800-registration-safe is enabled
but waits for the component publication: 0/1,556 source rebuilds, 32-module
canary pending. Replay has 5,763/146,440 receipts and yields the active-user slot
to the component. Its displayed capacity ETA excludes candidate contention.

Host free: 155,050,917,888 internal / 343,867,531,264 external bytes.
The retained scheduler sample peaks at 3,185,819,648 bytes since v4 startup;
transaction receipts and later milestones supply the block's final maxima.
Current replay links now point to v4; the original checkpoint database is reused.
No run payload was erased.

## Scheduled milestone: 20:45 UTC

The scheduler status observed at 20:45:56 UTC has component source builds at
84/93, up from 81 at the first milestone. The next source transaction is
`Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.SiegelEisensteinSecondTermHypotheses`.
The last completed module took 1,676.896 seconds. No source, kernel or statement
failure is reported; inventory, rebuilt replay and target gates remain pending.
No new savings are published. B800-registration-safe still waits for the
component publication: 0/1,556, canary pending. Baseline coverage remains
5,763/146,440; the active-user policy assigns its sole worker to the component.
The replay ETA is a capacity estimate excluding candidate contention, not a
finish commitment.

Host free: 148,565,311,488 internal / 343,928,995,840 external bytes at the
snapshot. Retained scheduler minima are 146,843,869,184 internal and
343,864,287,232 external bytes. Scheduler peak owned RSS is 8,910,077,952 bytes
(8.30 GiB), below the 36 GiB limit. No run payload was erased; services and
plans were left unchanged. Next scheduled check: 22:45 UTC.

## Scheduled milestone: 22:45 UTC

Checked at 22:48 UTC. Component source rebuilds are 86/93 (two more since the
20:45 checkpoint); `Development.AutomorphicArithmetic.AutomorphicVarieties.ModularityArgument.ThresholdArguments.DenseThresholdCases.TopMainZj`
is active. The last completed module took 3,723.507 seconds. Source compilation
is making checkpoints; no cap restart or service-policy change is needed.
No failure is reported. Inventory, rebuilt kernel replay, axiom audit and exact
statement gates are still pending, so no additional savings are published.
B800-registration-safe remains at 0/1,556 with its canary pending, waiting for
component publication. Baseline coverage is unchanged at 5,763/146,440 and
continues to yield the active-user worker slot. The capacity-only replay ETA
moves with the observed idle mix; it excludes candidate contention and is not a
projected calendar completion under the present queue.

Snapshot free: 141,308,547,072 internal / 343,928,328,192 external bytes.
Scheduler minima: 139,410,251,776 internal / 343,864,287,232 external bytes.
Scheduler peak owned RSS: 11,507,335,168 bytes (10.72 GiB). All resource guards
remain satisfied. Services continue unchanged, with records preserved and no
run-payload erases. The next model check is the final 00:45 UTC milestone;
the persistent pipeline remains authorized after the block ends.

## Final checkpoint and continuation

Final service snapshot: 2026-12-09 00:46:23 UTC (01:46 Madrid), 7 h 54 m 39 s
after block start. Component source builds reached **88/93**, seven new completed
source checkpoints this block. The active module is
`Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.EveryCharacterOfLiteratureOfVWin`;
the last completed unit, `VwinOfRow`, took 3,105.726 seconds. Five source units
remain including the active one. Inventory, fresh rebuilt kernel replay, axiom
audit and exact statement diff are not complete. A005 is not published. Its
71-module / 4,534-line / 74,838-token savings remain projected. No new kernel or
statement failure is reported; pending gates are not counted as passes.

B800-registration-safe is enabled but has not emitted or rebuilt its workspace:
0/1,556, canary 0/32. Its blocker is A005 publication, not disk admission. The
bounded route retains the 5.95 one-worker-day estimate, refitted by the service
when measurements arrive; there is no measured B canary cost or start-date ETA.
The full route remains time-refused. No larger successor is scheduled.

Baseline coverage remains **5,763/146,440** required modules (5,953 global
receipts including outside-cone modules). This block has no new replay rate:
replay yields to the candidate, including under four-slot idle/night policy
when its import-context memory reservation leaves no replay headroom. The prior
four-worker measurement is 4.848779 s/module. The displayed 2026-12-26 15:11 UTC
capacity ETA uses the observed 26.47% idle mix and excludes candidate contention;
there is no defensible calendar finish projection while that contention remains.
Accepted savings remain zero; the protected five-module A002 publication remains
rebuilt-kernel, unchanged. Source build progress does not change those tiers.

| Resource | Block start | Final service snapshot | Recorded minimum |
|---|---:|---:|---:|
| Internal free bytes |161,755,811,840|139,846,082,560|139,410,251,776|
| External free bytes |346,280,271,872|343,926,861,824|343,864,287,232|

Persistent v4 scheduler peak owned RSS is **12,364,021,760 bytes (11.52 GiB)**.
Final owned RSS is 11,470,127,104 bytes. Earlier preview 3 exporter peak is
1,919,991,808 bytes, measured separately; these are not a sampled concurrent
sum. Native fixtures were serialized before the live candidate service. All
recorded free-space and memory limits pass. Other host work also changes free
space; this table does not attribute all host growth to these jobs. No internal
run payload or external attempt workspace was erased in this block.

Services remain running under caffeinate after this report. Their records,
plans, hashes and per-module checkpoints remain on the external volume. No
rebuild restarts from a baseline. The milestone heartbeat is paused at closeout;
it is separate from the persistent launchd agent. To resume a held job after
checking its stop receipt (these jobs are currently enabled):

```sh
S="$HOME/Library/Application Support/ProofReducer/rh-archive-1210-v4/rh-service"
"$S" start replay
"$S" start component
"$S" start class-b
# If the launchd agent was explicitly unloaded:
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/org.proofreducer.rharchive.plist"
```

The report's top commands show per-service status/stop operations. Normal
reconnect/reboot recovery is automatic. Unknown process termination and semantic
failure remain latched for investigation. Source checkpoints, not whole-block
restart commands, are the continuation boundary. Draft PR #18 remains stacked
on #17. No hosted workflow, merge, paid service or unrelated branch operation
was performed. Local validation remains 206 pure tests (200 passed, six native
skips), 20/20 native/archive controls and the 15/15 v4 maintenance tier checks.
The final export validation and its exact source pin are recorded below.

### Exact local validation commands

Run from the source worktree (or the sanitized export for the pure matrix).
The clean environment is required so pure fixtures do not inherit production
volume guards. Scratch stays on the external drive.

```sh
cd ${HOME}/repos/proof-reducer-stage1-rh-services
D=${RUN_VOLUME}/stage1-runs/rh-archive-1210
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
# Native archive controls were serialized before the live service:
source ${RUN_VOLUME}/stage1-runs/rh-archive-1209/resume-env.sh
export PYTHONPATH=${HOME}/repos/proof-reducer-stage1-rh-services
export TMPDIR="$D/tmp"
STAGE1_TEST_ARCHIVE_NATIVE=1 /opt/homebrew/bin/python3.13 -B -m unittest -v \
  stage1.test_archive.ArchiveNativeFixtures \
  stage1.test_archive_cut.ArchiveCutNativeFixtures stage1.test_archive_tiers
```

Do not rerun the native controls alongside the live heavy scheduler. The
recorded clean-export pure run exercises no archive project rebuild. Production
service source is frozen at commit `60be606` plus the runtime-v4 per-file hash
manifest; later report/export-helper changes do not mutate that live runtime.

### Final unpushed export

`release-final` uses the final measurement source pin
`b79ebb0297a1637b6e5a85fc3c32a75c6f8d9a58`; subsequent source commits record validation and prose
corrections, not new measured savings. Export root commit
`7311b70135faaea99d9fb55e5bdd2004e2be8d9d` has one commit, no remotes and remains unpushed.
5,852 files, 210,481,958 exported bytes, no omitted files; scan has zero residual
secret/email/personal-path/excluded-reference findings. Five large-file flags
are text/compressed evidence, with no large binary payload. Redactions: 456,983
locations, 165 portable-code locations, two excluded references, one synthetic
credential and one synthetic email. Export took 191.997 seconds and peaked at
2,357,215,232 bytes (2.20 GiB), measured separately from the scheduler.

The clean export matrix passes: 206 tests, 200 passed and six native skips,
1.224 seconds. Production guards/native flags/PYTHONPATH were removed; TMPDIR
was external. Receipt JSON and log SHA-256 are in the curated evidence directory,
whose SHA256SUMS covers the final small evidence. The export stays a preview;
source-only documentation corrections after its input pin are not backported
into that frozen tree.

After export and validation, host free is 139,829,514,240 internal /
343,496,695,808 external bytes. The export's recorded end checkpoint
was 139,834,441,728 internal / 343,468,761,088 external bytes; its external value
is lower than the scheduler-only minimum in the earlier table. Both remain
above the floors and reserves. No cleanup erase was performed. Hosted workflow
436500140 was read-only checked as `disabled_manually`. The heartbeat is paused;
launchd services are unchanged and running. Block closeout completed before
00:51:44 UTC.
