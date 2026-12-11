## PR G — final Stage 1 result, 2026-12-05

Runtime c6123590b9b1f74d087eb326a96aafd4050ef27d; PR 12 stacked on PR 11.
Nonvanishing A5 accepted 3089 commands / 60272 lines /918652 tokens / 4690 net
compiled records. Current alias points to generated-g-1204/nonvanishing-generated-A5/result,
resolved A/candidate. Closure 2924 files /338757 lines /4268818 tokens / 44402 records.
Two builds, no bisections/restores. Build, exact source inventory, generated audit,
fresh stock kernel replay, axiom audit and exact statement diff passed.
Independent validation completed before alias promotion. New generated events:
1969 disappearance, 368 appearance, 30 owner changes;2367 total, 1017 of retained
source owners. No kernel or statement failure. GRH skipped; its current result
remains 803 /298537 /4492258 / 64528.

All project compiler jobs stopped. A5 is published and current: never erase it.
Both verified baselines, all records and Mathlib/helper caches remain protected.
The approved failed PR F resume 1/recovery 2 build state and, after A4 stopped,
A3 build state were erased with per-erase host measurements. The old A3 active
marker is historical; an ended receipt records the transition. A3's caches and
records remain. A3 is not A5's workspace. Future unpublished attempts must have
their build workspace cleaned before another attempt; keep records/caches.
Never erase published/baseline/current-linked or active workspaces.

The same-path setup discount was refused on the full NN rebuild because setup
byte hashes changed. Use the standard retained clone with all setup writes
budgeted. Policy v2 hash-binds four cached Mathlib source/.ilean/.olean anchors
to classify their generated copies; source and unknown inventories stay exact.
Adapter.py, Native.lean and runtime.py remain identical to PR 11.
Final runtime pure CI 98; CI 22 rounded runner minutes, 28 configured max.
Native v2 fixtures passed on both pins. Project tier: kernel.
A5 wall 6473.049 s;peak 16664264704 B;minfree 51722838016 B.
15 GB floor, 11 GB shutdown reserve, 27 GB outer stop, 36 GiB RSS, one heavy job,$0,
no merges. Fixed eight-hour deadline unchanged.

[Final cumulative report](STAGE1-RESULTS.md).
[PR G attempts, generated changes, resource and cleanup evidence](STAGE1-GENERATED-AUDIT-2026-12-04.md).
Run root ${HOME}/stage1-runs/generated-g-1204; CURRENT-HANDOFF.json records
terminal state and current paths. Runtime source hashes were frozen throughout.

## PR F — reruns compiled; inventory rejected; current results unchanged

2026-12-04. Worktree `${HOME}/repos/proof-reducer-stage1-expected-generated`,
branch `codex/stage1-expected-generated`, draft PR 11 stacked on PR 10. Runtime
source `fa402cd`; Stage 1 tree `3a4d468112bac483c8c5f5cd73035987690cac21` equals
the 91-test CI head. No merge or product-code change during the continuation.
Run root `${HOME}/stage1-runs/expected-f-1204`; `CURRENT-HANDOFF.json` and
stopped job/spec/source snapshots are authoritative. All compiler jobs stopped.

Current Nonvanishing: `relax-e-1203/nonvanishing-refined-recovery/result`,
2924 files /399029 lines /5187470 tokens / 49092 records. Current GRH:
`reference-1202/grh-final-prune/result`,803 /298537 /4492258 / 64528. Aliases,
baselines and frozen cones unchanged. PR F accepted 0 new commands/lines/tokens/
records. Nonvanishing 1088 and 62 compiled then failed inventory; their 596/35
bisects were disk-refused. GRH 91/43/14/8/4 compiled and failed inventory;
three-command final split hit its phase time limit. No new edited kernel gate.
Independent source/inventory/snapshot collectors passed for all three runs.

The first NN failure had 566 events/327 modules, 515 events with retained in-cone
source owners. GRH had 19 events/15 modules, 17 with retained in-cone owners. A
bounded NN recovery held 811 commands directly and 196 source dependencies; 62 of
81 remaining fit. Its only remaining differences were activeParents.eq_1 and
lowCanonicalPrimeFamily.congr_simp copy placement. Source definition 7002 was
retained while caller 7003–7007 cuts were proposed. No deleted command was shown
logically necessary by a kernel failure; these are inventory-stability findings.
Do not silently excuse helpers of retained definitions or cone-owned families.

Keep 15 GB of host free space, an 11 GB Mac shutdown reserve, a 27 GB supervisor
stop and a 36 GiB owned RSS limit. One heavy job, $0, no allocated-size cap. Rerun minimum free 28358909952 B; peak owned RSS
37209440256 B (34.65 GiB). Latest free/admission is in current handoff; recompute.
At about 29.4 GB free, NN's 29,560,505,344 B clone requirement refuses another copy.
The minimum source-closed remainder command 3075 would affect 83 modules with
553,744,157 B growth; its prepared spec is `nonvanishing-expected-A-minimal1-spec.json`.
It is not started. Within the original block, launch it only if fresh copy/build/
export/time admission passes; no reserve reduction. Original heavy cutoff
17:35:53 UTC; final block deadline 17:55:53 UTC. GRH's smallest measured recovery
needs 32,458,713,414 B free, including its 6.3 GB export/metadata margin. Wider failed
source groups remain conservatively retained, not individually proved necessary.

Only tool-generated stopped failed-candidate root build payload was erased;
every setup/trace/cache/log/receipt/provenance/evidence child remains. Root build
scratch is already cleaned. PR E's 1759-file setup proposal remains unapproved.
The older approved 1800-file list was checked: all already absent. No additional
protected erase is authorized. A schema-less operator proposal failed before
copy/build; its corrected versioned file adds schema 1 only, with both preserved.

Kernel/full/stream CI 47314764466 passed both pins at 7 dd 667 f; current 91 pure
checks passed 47317639672 at aef408e. All kernel-related files are byte-identical
to the full-tested source. Total 914 runner seconds / 18 rounded minutes against
30 cap; no additional CI for unchanged code/documentation. Registered workflow
works; no settings change needed. No baseline build is a fallback.

Read [rerun report](STAGE1-PR-F-RERUNS-2026-12-04.md),
[inventory policy and CI](STAGE1-EXPECTED-GENERATED-2026-12-04.md), and
[stage results](STAGE1-RESULTS.md). Historical headers below describe older runs.

<!-- PRD-FINAL-STATUS -->
## PR D — project work complete; hosted checks follow publication

Branch `codex/stage1-finish-a`, worktree `${HOME}/repos/proof-reducer-stage1-finish-a`, stacks on open PR #8 at `d17ead3`. Final runtime/source bindings and exact reproducer arguments are published under `docs/evidence/finish-a-2026-12-03`; authoritative report: `docs/STAGE1-FINISH-A-2026-12-03.md`.

**2,102 additional Nonvanishing A commands accepted**: 34,199 lines / 523,281 LeanLean tokens / 2,932 compiled records. The unchanged complete kernel-tier gate and independent source/inventory reconstruction passed. `~/stage1-runs/nonvanishing-current` points to `finish-a-1203/nonvanishing-recovered-a/result`. Readable GRH and both baselines remain unchanged. The remaining 87 A commands have conservative inventory/source-group retention or bounded withdrawals; individual necessity is unresolved. Three later continuations accepted zero. The final three-command control compiled 124 modules but failed two missing / one extra frozen-cone-key record occurrences under changed module ownership. Do not weaken the gate or claim these were accepted cuts.

All six owned proof jobs are terminal; no further local proof job is queued. Both C ledgers are complete (GRH 252 / NN 4,057 canonical, NN 4,052 live), with full frozen-edge coverage and top-20 rankings. Single-policy relaxations are hypothetical, especially generated-family guards (177 GRH / 3,124 NN C→A). Ten B failures replay exactly: nine valid edits with proof failures, one conditional eligibility/application bug already guarded in PR C.77 pure tests and both explicit pinned stream comparisons pass. Prior local pinned kernel fixtures pass; final hosted kernel/full results are in branch/PR checks after the publication push.

Hosted jobs are serialized with a 22-runner-minute maximum against the 30-minute block cap; included quota/$0 limit confirmed. No local heavy job may overlap a hosted compiler job. The GitHub connector's repository read returns 404; authenticated `gh` works, so use it for this repository's PR/Actions operations. No merge or project baseline/cone rebuild. Keep other work running. Hard internal floor 15 GB, 11 GB shutdown reserve, owned 36 GiB RSS, one heavy job,$0. More conservative measured block minimum 29.337 GB, peak 17.86 GiB. Both exact setup-file exceptions (3,678 and 1,005) are completed with receipts; no broader setup erase is approved. W006/W012, baselines/current results, caches/logs/receipts/provenance/evidence remain protected.

Read `${HOME}/stage1-runs/finish-a-1203/CURRENT-HANDOFF.json` for the live publication/CI state, exact head SHA, PR URL, CI run ID and final host free-space observation. The block ends2026-12-03 17:26:36UTC. Only remaining work is final publication/check verification/report; no further A retry.
<!-- /PRD-FINAL-STATUS -->

<!-- PRB-LIVE-STATUS -->
## PR B — local work complete, 2026-12-02 22:42 CET

Branch `codex/stage1-full-sweep`, final runtime source **2b52dc6**, worktree
`${HOME}/repos/proof-reducer-stage1`. No active Stage 1 compiler jobs or
supervisors remain. No project baseline rebuild, merge, paid resource, or
other job/service restart. PR 6 remains open/c376b396; PR B is stacked on
stage 1-trimmer. Final hosted CI follows the single publication push; its branch
checks and final PR description are authoritative. Do not restart heavy jobs.

Verified PR B increments:
- GRH: 11 commands/14 compiled records/126 lines/2013 tokens, 32 rebuilds,
  6369.297 s, peak 13.35 GiB, minfree 31.811 GB. Closure 803 files/299720 lines/
  64723 records/4509749 tokens. Stock replay passes; Main export byte-identical.
- Nonvanishing: 38 commands/38 records/1180 lines/19263 tokens, 67 cumulative
  rebuilds (22 interrupted+1 checkpoint+35 resumed+9 optional instances),
  active 13510.021 s, elapsed 16078.596 s, peak 9.96 GiB, minfree 19.081 GB while
  owned jobs active. Closure 2924 files/439860 lines/52496 records/5822589 tokens.
  Fresh stock replay and unchanged target/axiom/inventory gate pass. Optional
  instance pass accepted 0; a broad module has 2593 root importers. Bound
  withdrawals do not prove necessity. All proposals accounted for in evidence.

Canonical aliases promoted atomically after independent validation:
`~/stage1-runs/grh-current -> sweep-1202/grh-sweep/result`;
`~/stage1-runs/nonvanishing-current -> sweep-1202/nonvanishing-instances-sweep/result`
(the latter resolves to the verified resumed ordinary candidate). All previous
published sources, baselines, cones, logs, exports and evidence remain.
Promotion receipt binds results.json; do not rerun promote-sweeps.py.

A known phase-budget stop exposed post-exit group PermissionError in the optional
pass. Audit found no owned Lean/Lake processes. Final correction tolerates that
only when ps confirms no living group; unknown/live groups still error, and
reentrant stop handlers are ignored.37 mechanics tests pass; expanded sweep/
checkpoint/instance-only kernel fixture passes both pins after the correction
(57.003 s/56.952 s).13 gate/helper invariance checks pass against PR 6. Exact earlier
runtime sources/Git bindings remain preserved; the late fix changes no proof gate.

Required 15 GB host free was breached after the initial owned jobs had stopped:
9.255 GB observed as macOS swap grew. User reclaimed space before recovery;
26 GB stop threshold then provided 11 GB shutdown reserve. Current pre-CI free~32.3 GB.
Only generated failed candidate copies were erased: initial NN ordinary and
optional NN instances, with host-free point changes+153378816/+349335552 bytes.
Each preserved 3354 protected paths, including 2962 setup files; no outside cache,
original source, retained build or published result was erased. Other jobs/swap
files left untouched. Old 13:25 task 48 SIGTERM sender remains unknown; old probe
and all daemons remain unrestarted. All raw diagnostic data stays outside Git.

Full report: docs/STAGE1-SWEEP-2026-12-02.md; evidence index:
docs/evidence/sweep-2026-12-02/README.md. Control/raw logs/large exports:
`${HOME}/stage1-runs/sweep-1202`. Hosted CI budget 30 runner minutes, configured
maximum 18/run(2+8+8), included quota/$0 confirmed. The initial publication CI passed all three jobs using 11 rounded runner
minutes (zero billable milliseconds). A reporting clarification of sampled
command-range containment triggers one updated-head check;11+18 configured
upper bound<=30. No CI minutes were used before the initial publication push. Actions enabled/active API receipts archived. Final CI timing receipt
will be kept in that control directory; avoid a doc-only second CI push.
<!-- /PRB-LIVE-STATUS -->

# Stage 1 work block — December 1, 2026

## Historical PR B status snapshots — superseded by the header above

These snapshots are preserved for chronology. Their active PIDs and dispatch
instructions are stale; use the current header and measured evidence instead.

CURRENT: GRH is COMPLETE: 14 new records / 11 commands, 32 attempts, 6369.297 s.
Final closure 803 files /299720 measured lines / 64723 records /4509749 tokens.
Fresh replay 1173.299 s passes; export SHAe 107d244811595ff6c90d1c1adc8ece782554ba9a23fd4f3a8fb0380176b892c
is byte-identical to retained input. Peak 14329774080 bytes; minfree 31811272704.
Instances skipped by remaining-time/cap. New source is grh-sweep/ordinary/candidate;
canonical grh-current alias still old until independent final validation.

Nonvanishing is NOW RUNNING: driver 64775/job 64780. Actual max 18789 s, cap 128;
ends by 23:13 CET with 30 min final reserve. Exact source snapshot and hash table
are saved automatically in nonvanishing-source-snapshot. Code head 45548c5.
DO NOT CHANGE stage 1 Python/Lean while this job runs (build capture is read from
its source path on each build). Docs/control/report changes are independent.
Use serial-state.json, nonvanishing-sweep-job.json and its checkpoint; source
gates remain unchanged. No second heavy job. Do not restart anything after an
unknown signal. GRH known-error sentry should now exit itself.

Control scripts collect-sweep.py and render-sweep-report.py are prepared.
Collector validates both terminal outputs before final report: source overlays,
counts, exact winning post-build inventory, kernel receipts and export hashes.
Do not run it until BOTH case checkpoints are complete; it reads large exports.
It writes docs/evidence/sweep-2026-12-02/results.json and per-case evidence.
Final renderer then fills docs/STAGE1-SWEEP-2026-12-02.md (currently a running draft).
Final CI and PR B creation/push remain; no Actions minutes used in this block yet.
35 tests pass. Private connector 404 but local gh works; no merges.


Latest control update: Nonvanishing uses coarse module recovery before command
recovery, cap 128, and the remaining block time (max 21600 s), clamped to the same
23:43 CET deadline minus 30 min for finalization. GRH remains its original
10800 s/cap 32 run. Current 35 planner/mechanics tests pass. No heavy restart.

Branch `codex/stage1-full-sweep`, based on unmerged PR 6 (`stage1-trimmer`,
c376b396). Local commits 59ccb1d and 2a13bf6; not pushed. No merge authorized.
Read the latest user instruction: full compiled/.ilean classification, all-command
sweep readable GRH first then Nonvanishing, frozen cones/retained builds only.
Block 15:43–23:43 CET December 2; exact deadline in
`${HOME}/stage1-runs/sweep-1202/block-policy.json`. $0, >15 GB internal free,
36 GiB owned RSS, one local heavy job. Failed-candidate scratch erasure only.

Live state: `sweep-1202/serial-state.json`, `grh-sweep-job.json`, and
`grh-sweep/checkpoint.json` (exclude huge active_edits when printing). GRH driver
27556/job 27577 is detached and running. Attached controller 82231 waits for it,
checks unexpected-signal evidence, then runs Nonvanishing. Sentry 67054 cancels
ONLY a current owned GRH Lake build AFTER a definite fatal compiler diagnostic;
each controlled SIGTERM has a receipt in `grh-controlled-build-stops.json`.
Never confuse these known failure stops with the old 13:25 task 48 signal.
The light controller was replaced without stopping/restarting the heavy job.
GRH's exact startup Python source is hash-reconstructed in grh-source-snapshot;
two later signal-diagnostic additions are separate from its runtime. Future/NN
runs use build_capture.py, tested for failure stop, forwarding and reaping.
Do not start a second heavy job. Controller/driver files are outside the repo.

Both v9 classifications are complete and saved in docs/evidence/sweep-2026-12-02.
No source elaboration: 60.705 s GRH and 60.984 s NN. GRH current 64737 records:
647 deletable / 13471 helpers of in-cone command / 21 instances / 153 syntax etc
/484 unmapped. NN current 52534:9916 / 5684 / 78 / 4198 / 5885 respectively.
GRH upper 415 commands, 3303 lines, 48863 tokens. NN upper 6571 commands,
114458 lines,1763504 tokens. Cached random 200 exact span agreement 196/200
and 189/200; additional outside-cone64/73 and 175/200. GRH has only 73 exact-name
outside-cone cached records. Imported realizations and unmapped syntax are
reported differences, not fabricated perfect agreement. No mismatching proposed
local ordinary deletion. Full gate remains mandatory.

GRH started 16:14 with 10800 s, 32 rebuilds (one final slot reserved),1800 s per
build/final rebuild and 2700 s gate. NN max 14400 s, 32 rebuilds, 3600 s rebuild/final,
2700 s gate. Driver clamps to block deadline minus 15 min. Optional instances last.
Original closed baselines and frozen cones remain; no baseline build. Existing
canonical aliases still point to December 2 follow-up outputs; do not promote an
unverified subset. Source plans cover generated copies globally (`global-key`)
and exact check_inventory/gate functions are unchanged. New full-sweep plans
must resume with sweep, not legacy probe.

Local planner/mechanics 34 tests pass (32 before fail-fast additions). Kernel+
stream fixtures passed both pins before those logging/fail-fast additions
(184.988 s and 252.566 s); new sweep fixture independently passed both. Final
hosted CI is pending, budget 30 runner minutes, user-confirmed free quota/$0
limit. Prefer one final push; workflow is bounded. Final report still needed:
classification table, closure files/lines/declarations/tokens before/after,
rebuilds/restorations/reasons, wall/RSS/minfree, SIGTERM finding, PR B URL.

Old task 48 remains stopped. Investigation in evidence/SIGTERM.md cannot recover
a sender: Pueue Killed means ANY signal, daemon logs empty, no matching launchd,
Codex/shell/tool-call sender or guard trigger. No old job/daemon restarted.

---


## December 2 follow-up: published proof results

Read `docs/STAGE1-FOLLOWUP-2026-12-02.md` and
`docs/evidence/followup-2026-12-02/`. Both retained project baselines and frozen
cones were reused; no new project baseline build. Code checkpoint `8c1b097`
adds accounting, opt-in kernel-tier probes and the measured streaming bounds.
The original audit helper, counter, retained identity checks and existing gate
methods remain unchanged. The compiled reader has its own source hash/cache key.

Published aliases now point to `${HOME}/stage1-runs/followup-1202` results:

- `nonvanishing-current`: 18 new records removed (nine syntax, nine generated-family),
  plus two prior removals. Final 2,924 files / 441,040 lines / 52,534 declaration
  records / 5,841,852 tokens. Source manifest SHA-256
  `5c6e50bb7b2d040efe6b8636d444aa4a6bb890c8631682c8a8340386b6f69125`.
- `grh-current`: four new records removed, after the earlier one-module cut.
  Final 803 files / 299,846 lines / 64,737 records / 4,511,762 tokens.
  Source manifest SHA-256
  `80d775efd96d7e6bd25735b467bdadb9905149c129dd829ad296047393b09822`.
  Fresh stock replay passed in 1,239.201 seconds; protected export bytes match
  the retained baseline's SHA-256 exactly.

Task 48 received SIGTERM and its wrapper ended Killed at 13:25:27 CET without a
recorded resource/time guard trigger. Its child completed a verified fallback.
Ordinary recovery was withdrawn and instances were not reached. Original parent
monitor remains a stale `running` snapshot; the separate terminal reconciliation
and promotion receipts preserve the actual outcome. Sender/intent are unknown;
a user clarification was requested before any restart. Do not restart
Nonvanishing without resolving that intent. If authorized, use its published
fallback and cached inventories with `--inspect-modules 0 --buckets other,instance`.
A passing intermediate subset is not counted as an accepted publication.

GRH task 47 completed after sixteen additional inventories and a real
four-command attempt. No local heavy job remains; Pueue group
`stage1-followup-1202` is paused. Raw run control, receipts and workspaces are
under `${HOME}/stage1-runs/followup-1202`. `collect.py` validates source/plan,
statements, exports and counts before writing repository evidence. `promote.py`
checked each canonical alias against its prior target before atomic replacement.
All earlier inputs, successful outputs, setup state and evidence remain.

Local validation passed: 28 planner/mechanics tests and eight kernel/stream tests
on each supported Lean pin. Hosted Linux CI and final readiness are recorded in
[PR #6](https://github.com/obartra/proof-reducer-dev/pull/6) and its checks; live terminal
metadata is in the control directory. This follow-up has a 30-runner-minute cap,
$0, no merges, >15 GB internal free space, 36 GiB owned RSS and only failed
candidate scratch cleanup. Minimum observed project-run free space was 47.33 GB;
peak owned RSS 13.74 GiB. Probe mode is kernel-tier only and refuses to downgrade
a full-tier result; ordinary trim retains full Comparator support.

The first foundational Nonvanishing batch was checkpoint-stopped before
acceptance because it affected 2,856 local modules. Selection now uses transitive
rebuild dependents, a 64-module affected bound, sixteen additional inventories
and four commands per bucket, instances last. The eight-hour follow-up wall
guard reserves fifteen minutes for final CI/reporting. The private GitHub
connector returns 404; local `gh` works. No merge is authorized.

The sections below describe the completed previous block, not active jobs.

This work belongs to `stage1-trimmer`, draft PR #6. The code at `238bf52`
passed current kernel, full Comparator and stream/import fixtures on Lean 4.35.0
and 4.34.1. Later commits may contain documentation only. No merge is authorized.
The original checkout remains on its original branch; do not touch
`REDACTED_EXCLUDED_REFERENCE`.

## Completed, 03:10 CET December 2

All owned proof, storage and profile jobs are finished. The accepted aliases are
`${HOME}/stage1-runs/nonvanishing-current` (two declarations removed) and
`${HOME}/stage1-runs/grh-current` (one module removed, no further declaration
cut). Their source hashes and gate receipts were checked at 02:50. No merge or
further CI run occurred. The resource observer is stopped and the owned queue is paused.

Read `docs/WORKBLOCK-2026-12-01-REPORT.md` for final results and
`docs/evidence/workblock-2026-12-01/INVENTORY-FINAL.md` for every run directory.
The private backup move is complete; its old internal path is absent. External
partition consolidation remains blocked by 116.3 GB of native payload plus full
verification; all migration volumes remain. The native target filesystem check
passed. The later sections preserve operational history; use the live
`workblock-1201/CURRENT-HANDOFF.json` for terminal state, not old job instructions.

## Resource and preservation rules

The block runs from approximately 19:10 CET December 1 to 03:10 CET December 2.
Cost is $0. Run one heavy local job at a time, with aggregate job RSS at most
36 GiB. Keep internal volume free space strictly above 15 GB. There is **no
allocated-size cap**: APFS clones share blocks, which directory allocation totals
count repeatedly. Distinguish observed volume-free-space changes from directory
allocation. The resource watcher asks owned drivers to checkpoint below 16 GB;
the trimmer also reserves 512 MiB above its configured floor.

Do not erase retained baselines, published results, setup JSON, logs, receipts,
evidence, provenance or caches outside the exact approved scopes. The user
approved generated build output from stopped bounded/live attempts and the
tool's own failed/superseded candidate scratch; exact paths and measured changes
are in `docs/evidence/workblock-2026-12-01/`. The old full Nonvanishing workspace
was separately approved for retirement only after its closure replacement passed
the kernel gate. Its 169 nested evidence/log/receipt paths were preserved first.

All run workspaces moved by a verified same-volume rename to
`${HOME}/stage1-runs/overnight-1201`. The relocation receipt verifies 944,850
entries. `${HOME}/stage1-runs` is a real private directory outside the known
cloud-sync roots. Compiler installations remain read-only in Documents.

## Current work and controller

Read `docs/WORKLOG-2026-12-01.md`, then the live state at
`${HOME}/stage1-runs/overnight-1201/workblock-1201/CURRENT-HANDOFF.json` and
`monitor.json`. The controller is `supervise.py` in that directory. It submits
serial tasks to Pueue group `stage1-workblock-1201`; if its socket is denied, the
user authorized a direct nohup fallback with the tool's own checkpoints/limits.
Do not start a second supervisor while its `active` record is set. Stop only the
owned supervisor if maintenance is needed, and leave the proof/copy driver alone
unless a checkpoint stop is intended. Use filtered Pueue status; raw queue
records can include environment credentials.

Use `/opt/homebrew/bin/python3.13`, not the system Python 3.9. Toolchain paths are
under `${HOME}/Documents/Codex/2026-11-30/new-chat/work/lean-4.34.1-darwin_aarch64/bin`
and the analogous 4.35.0 directory. Unset `ELAN_TOOLCHAIN`, `LEAN_PATH` and
`LEAN_SYSROOT` before invoking pinned jobs.

### Archive move before remaining proof trials

The user's initial deletion request named a private Hall/gogetink backup, not
the downloadable Lean archive. The full public Lean tarball SHA is
`9631b4f020199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc`;
its source/cache documentation does not restore this private backup. The user
instead asked to move the backup back to the external drive and fix its volume
layout. The complete internal payload has 248,660 files, 18 symlinks and
43,512,276,898 logical bytes, including duplicate samples. All 254,968 principal
certified entries matched fresh hashes, with zero missing paths or mismatches.

Copy control and every new manifest/receipt live outside the payload at
`${HOME}/storage-audits/sandisk-migration-2026-11-27/archive-return-20261201`
and `payload-erasure-review-20261201`. The target is
`${RUN_VOLUME}/internal-archive-backup-20261201`. The copy-only worker uses
16 MiB/s transfers and target hashes, rest intervals, hardware/UUID/error
monitoring, exact metadata/path checks, and retains source on any failure.
Synthetic full copy and retirement roundtrips passed, including bad-evidence
refusal and preservation of all other audit files. They used synthetic data,
not the real payload.

The real copy passed at 00:06:49 CET December 2 (Pueue task 36). All 248,660
files and 43,512,276,898 bytes matched, with exact metadata/pathsets and zero
physical errors or retries. The exact internal source was then retired at
00:09:18 after final checks. All 2,643 other audit files were hash-verified
unchanged. Internal free space increased from 19,959,656,448 to 63,725,658,112
bytes, an observed gain of 43,766,001,664 bytes. `retirement-complete.json` and
the parent's `ARCHIVE-LOCATION-20261201.json` identify the external destination.
Do not rerun retirement: the source is absent and the receipts must be kept.
The GRH operational clone was prepared next, and the proof scheduler restarted.

The external drive has two physical data partitions and seven APFS volumes.
Three temporary migration volumes hold needed staging/source-image/evidence for
an unfinished native restore. Keep them until that restore and evidence
relocation are verified. No partition changes have occurred in this block.

### Nonvanishing

Upstream revision: `3344da59991ed94f9ba711217b29c1d760badfa6`, Lean 4.34.1.
The protected target is `OAI.riemannZeta_ne_zero_of_seven_eighths_lt_re`.
The independent verified closed baseline is
`${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained`;
`${HOME}/stage1-runs/nonvanishing-current` now points to the accepted
`workblock-1201/nonvanishing-bounded/result`; the closed baseline remains retained. The old full workspace has been retired; historical receipts and
supersession notes remain.

The module pass retained 2,924 physical source files, 441,096 measured lines,
52,554 compiled declarations and 5,842,590 LeanLean tokens. Whole package before:
189,309 files, 27,659,537 lines and 437,103,926 tokens. The whole declaration
count is unknown because unrelated modules were never compiled. Lake exposes
257 aliases, so removed module names (186,642) exceed removed files (186,385).
The unchanged kernel gate passed in 1,648.088 s with 5,909,315,584-byte peak RSS.

The completed stream cone is in `workblock-1201/nonvanishing-declarations`:
8,596 indexed modules, 124,195 keys/owners. Its input identity, helper, counter,
compiler, mode and artifact hash were checked. It can be reused with
`--reuse-cone-from` and the closed verified baseline. The bounded `nonvanishing-bounded` run completed as Pueue task 37: all eight
source inventories passed; two declarations, eleven lines and 143 tokens were
removed, with zero restoration. Exact target statement, axiom audit, fresh
kernel replay (728.030 seconds) and post-build inventory passed. The accepted
closure is 2,924 files / 441,085 lines / 52,552 declarations / 5,842,447 tokens.
Receipt wall time is 1,393.818 seconds, peak RSS 7,400,046,592 bytes. Candidate
peak allocation is 23,677,562,880 bytes; peak observed volume decrease is
1,081,061,376 bytes, including concurrent host activity. Only eight of 2,721
potentially editable modules were inventoried; this is a bounded declaration
pilot, not an exhaustive declaration sweep.
The earlier controller's 25-minute search window was too short for that replay;
that job was stopped after indexing, before candidate edits.

### Readable GRH

Revision: `72fead102f663d5c7a407964a13dc0cf9d977207`, Lean 4.35.0, five targets.
Protected retained input: `grh-m1-recovered`; do not run Lake there. The helper
`prepare-grh-retained.py` completed `grh-operational-retained` in 73.697 seconds,
cloning the workspace and trusted evidence, validating the retained loader and
matching every protected original entry before/after. Source manifests match.
Free space during that clone was 63,695,785,984 → 63,544,688,640 bytes. The
supervisor now uses this operational copy; the protected original is unchanged.

GRH task 38 accepted its module cut: one Challenge module / five declarations /
eleven lines / 35 tokens removed. Export took 301.047 seconds; independent stock
kernel replay passed in 1,618.305 seconds. Exact five statements, axiom and
inventory checks passed. The accepted module phase took 2,178.773 seconds;
peak RSS was 11,381,473,280 bytes, minimum free 54,098,534,400 bytes.

The original job was stopped after this accepted checkpoint because a later
1,800-second candidate gate was shorter than the now-measured gate. All source
and evidence remain. `grh-closure-retained` is an independently cloned and
validated promotion (124.101 seconds, source manifest and inventory checked).
Its identity binds the closed source; its gate is the actual completed module
proof check, not an invented recheck.

GRH declaration task 39 completed successfully at 01:34:05 CET December 2 in
`workblock-1201/grh-trim-bounded`. Ten source inventories completed, eleven were
attempted, and the ten-minute planning cap conservatively stopped the last
setup. No safe deletion was proposed; 64,741 declarations remain, zero were
removed or restored in this pass. Its accepted source is unchanged from the
kernel-verified closed baseline. Receipt wall time 1,029.663 seconds, peak RSS
8,396,619,776 bytes; minimum free 54,161,199,104 bytes. The canonical
`${HOME}/stage1-runs/grh-current` points to the accepted result.

The automatic scheduler is stopped after both required cases completed. Manual
extras use `workblock-1201/extra-job.py` and the same mutable `monitor.json`.
The observer follows `monitor.json.active.out` and owned script/trim drivers;
read its current active record before starting any heavy job.
The original `grh-trim/size.json` holds original-to-module metrics; the bounded
run holds closed-baseline-to-declaration metrics. Combine their actual stages
for the full case report.

Whole input is 804 files / 299,913 lines / 64,746 compiled declarations /
4,512,680 tokens; closure is 803 / 299,902 / 64,741 / 4,512,645.
The actual outside-closure cut was the standalone Challenge only. The new
kernel export is 4,486,866,616 bytes. The original resource plan allowed two
exports plus the 15 GB floor and rebuild margin; the zero-deletion declaration
pass did not need a second export or replay. The accepted near-zero result
followed a real module build/kernel gate, stream cone and ten complete source
inventories.

## Tool behavior and validation

The module-closure pass precedes declaration indexing/pruning and labels
unrelated modules `outside-closure`. `size.json` separates closure and whole
package, module and declaration reductions, and unknown unbuilt declarations.
Files are counted once across Lake aliases. Lines are nonblank after comment
removal; imports remain lines. Tokens use the unchanged LeanLean counter.

Auto cone mode streams above a configurable 256 local-module threshold; small
fixtures retain import mode. Candidate copies use APFS clones, including warm
`.lake/build` and setup JSON. `--isolate-packages` keeps retained dependency
permissions unchanged. Each phase has a separate time budget; failed declaration
searches retain the last verified module cut. A bounded pilot can inspect modules
nearest the targets with `--max-declaration-modules`. Verified cone reuse never
replaces candidate gates and requires exact input identity and no module cut in
the indexing run; promote the closed source before reusable indexing.

Final CI run: https://github.com/obartra/proof-reducer-dev/actions/runs/46742963505
at `238bf52`: kernel/full/stream tiers pass on both versions. Seven dispatches
used 57 conservative rounded runner minutes of the 60-minute cap. No more CI
runs are planned. Actions works through the local CLI; a billing API 404 was a
credential access issue, and Os confirmed free quota or a $0 limit. The current
native kernel and stream prerequisites also passed on both versions. Raw logs
are hash-pinned in the CI evidence receipt.

The optional compact baseline was attempted as task 40 and stopped at 01:44:08
because the cold root rebuild could not fit the remaining block: 33 completed
steps were observed with over 760 pending. Its dependency pins matched, but
most root sources were renamed/changed, so the readable root build did not
supply a warm compact build. No compact kernel gate or trim result was accepted.
The raw source is unchanged; normalized source, partial build and every log are
retained in `compact-prepared-source` / `compact-verified-baseline`. Do not treat
that directory name as proof of verification: its checkpoint is incomplete.

The streaming profile completed two serial experiments. Python request 256 alone
remained constrained by native 128/192 MiB bounds (98 launches). An isolated
Native.lean fork with 256/384 MiB bounds reduced launches to 49 and steady index
time 416.112→269.446 s, exactly matching all 219,982 keys/owners. Production source
and defaults remain unchanged; a proposal patch and full report are under
docs/evidence/workblock-2026-12-01/GRH-STREAM-PROFILE.md. No further CI dispatch.

Extended Nonvanishing task 43 started 02:02 CET with 3000 s overall, 1200 s planning,
24 source inventories, 900 s rebuild and 1800 s gate budgets. It reuses the
identity-checked completed cone and requires the unchanged fresh kernel gate
for any edited result. Existing two-declaration accepted output remains the
fallback. Read monitor.json.active and the output checkpoint before any restart.

## End-of-search update, 02:39 CET Dec 2

Extended Nonvanishing task 43 is stopped and complete; no heavy job remains. All 24inventories completed. The two extra proposals failed a missing-reference compile and 900 s dependent rebuild cap. After restoration the candidate source manifest exactly matched the existing accepted two-declaration result; duplicate rebuild stopped by owned-driver SIGTERM, last verified fallback published, canonical best unchanged. Its fallback provenance restores 4 commands, not 2new removals. All 3354embedded protected paths remain after scratch cleanup (+342,982,656observed free bytes). Do not restart this same duplicate search.

The full run-directory inventory at 02:38 is under docs/evidence/workblock-2026-12-01/INVENTORY-FINAL.md. Top-level allocation 239,886,422,016 bytes double-counts APFS clone extents; actual internal free 50,286,968,832 bytes. No allocated cap applies. Original GRH metadata fingerprint and both retained closed source manifests remain unchanged. Current accepted aliases remain nonvanishing-current and grh-current under ${HOME}/stage1-runs.

Final follow-up: native-restore target passed fresh read-only filesystem verification at 02:42, saved source remainsRO. Historical completed prefix 99 batches/10.63 GB;116,331,659,434logical bytes remain, first unaccepted 99. Continuation references and preserved-buffer constraints are in native-restore-continuation.json. Do not remove recovery volumes before full native acceptance. SQLite-only frontier variants completed at 02:48:256 controls 30.909/31.919 s, 1024=26.008,4096=23.863; all 219982keys/owners exact and original DB/source unchanged. All heavy jobs stopped; observer only until 03:10. Accepted aliases both source-hash checked 02:50.

For a later Nonvanishing search, use `nonvanishing-closure-retained` with the identity-checked cone under `nonvanishing-declarations`, and compare any accepted result against `nonvanishing-current`. The current alias identifies the accepted edited output, not a newly rebased `load_retained` input: resuming directly from that output requires a separate source/inventory identity promotion. Keeping the unchanged closure/cone avoids re-indexing while retaining the accepted two-declaration result as best fallback.


PR C 2026-12-03: branch codex/stage1-reference-pruning on PR 7(5864bb4), runtime commits 5fbabc7(GRH)/7016bd8(NN). Both retained baselines and frozen cones reused; no baseline builds/merges/paid resources. GRH 125 commands/195 records/1183 lines/17491 tokens removed; NN 150/152/2797/50590.0project hints accepted. Latest aliases in ~/stage 1-runs independently validated. NN 31 generated-helper counterexamples movedC, fullAspaceblocked, finalsmallApassed; postA Bdeferred for complete-gate time.61mechanics/nativebothpinspass. See docs/STAGE1-REFERENCE-2026-12-03.md and docs/STAGE1-CONSOLIDATION-2026-12-03.md for all counts/limits/evidence/proposed erases. Manual cleanup only 2397failedGRHcompiledscratchfiles, host 32.053 GB→34.346 GB(+2.293GBobserved),0setupfiles. All other payload erases await Os; keep both baselines/latest/backing/sharedcaches and all records. HostedCI/verdict is in PRchecks/final handoff, cap 30runner minutes.
