# Stage 1 PR B — full sweep, December 2 2026

Status: completed bounded attempts; see per-project outcome below.

Branch `codex/stage1-full-sweep` started at unmerged PR #6 head `c376b396`. No merges. Retained verified builds and frozen cones were reused; no project baseline rebuild. Cost $0; required internal free floor 15 GB, owned RSS cap 36 GiB, one local heavy job. The post-stop disk-floor breach is documented below. Only failed-candidate scratch cleanup is authorized.

## Classification without source elaboration

Counts are compiled root-package records `(module, Lean name)`, including repeated generated copies. The current input already contains four GRH and 20 Nonvanishing record removals from earlier verified runs. The frozen cone itself is unchanged.

| Item | Readable GRH | Nonvanishing closure |
|---|---:|---:|
| Current closure records | 64737 | 52534 |
| Frozen cone records within closure | 49961 | 26773 |
| Deletable ordinary-command records | 647 | 9916 |
| Helpers of an in-cone command: retained | 13471 | 5684 |
| Instances / deriving families: retained by initial sweep | 21 | 78 |
| Syntax / attributes / scoped / initialization: retained | 153 | 4198 |
| Unmapped: retained | 484 | 5885 |
| Deletable physical source commands | 415 | 6571 |
| Upper-bound removable measured lines | 3303 | 114458 |
| Upper-bound removable LeanLean tokens | 48863 | 1763504 |
| Classification wall seconds | 60.705 | 60.984 |

The upper bound applies to this mapper and conservative retention policy, not to unmapped source. A source build can require lemmas absent from the final proof-term cone; those deletions must be restored. A command mapped to any cone constant stays intact. Generated-family ownership inferred from retained ranges/names is provisional: an unexpected generated inventory change rejects the trial rather than expanding the deletion plan. Instances/attributes of such a command are counted in the helper bucket, not twice. Source lines are nonblank after comment removal; files count physical root-package Lean paths. The unchanged LeanLean counter includes declaration overhead and excludes comments/imports.

### Independent cached-inventory sample

| Project | Random 200 command-range agreements | Extra outside-cone agreements | Available exact-name outside-cone cache |
|---|---:|---:|---:|
| GRH | 196/200 | 64/73 | 73 |
| Nonvanishing | 189/200 | 175/200 | 665 |

Seed `12022026`. Agreement means `new.start ≤ cached.start < cached.end ≤ new.end`: the mapped atomic command contains the cached inventory range. Leading comments/wrappers and nested ranges can expand its boundaries; these counts do not assert identical byte boundaries. Available comparison populations are 874 records from 26 GRH modules and 1,375 records from 40 Nonvanishing modules. The random 200 comes from records with those cached elaborated inventories, rather than uniformly from the entire closure; the additional sample checks up to 200 outside-cone records. GRH has only 73 such exact-name cached records, so all 73 were checked. Differences include imported equation/simp realizations mapped to their defining command instead of foreign-file coordinates in the realizing module, and conservatively unmapped syntax. These are explicit differences, not 100% agreement. No mismatching proposed local ordinary deletion was allowed. No new source inventory elaboration was performed. Full examples and every classified record/command, source/artifact hashes and sample rows are in the two `*-classification/` evidence directories.

## Sweep results — closure scope

The first candidate deletes all eligible ordinary commands together. Failed trials bisect module groups in reverse topological order, then commands. Every acceptance requires a final combined rebuild, exact compiled inventory, unchanged target type/owner/axiom checks and complete fresh stock-kernel gate. Build-only checkpoints are unpublished. Optional instances run last from a separate verified warm clone.

| Project | Files before→after | Lines before→after | Records before→after | LeanLean tokens before→after | New records removed |
|---|---:|---:|---:|---:|---:|
| GRH | 803→803 | 299846→299720 | 64737→64723 | 4511762→4509749 | 14 |
| Nonvanishing | 2924→2924 | 441040→439860 | 52534→52496 | 5841852→5822589 | 38 |

| Project | Rebuild attempts | Elapsed wall minutes | Peak observed proof-job RSS GiB | Minimum free during owned runs GB |
|---|---:|---:|---:|---:|
| GRH | 32 | 106.15 | 13.35 | 31.81 |
| Nonvanishing | 67 | 267.98 | 9.96 | 19.08 |

### GRH

Result: `${HOME}/stage1-runs/sweep-1202/grh-sweep/ordinary/candidate`. Source manifest SHA-256 `4aa6cf87274c8f46dfc2cbd7bf6ee4a957b09e88902935962bf62afb96380413`; gate SHA-256 `3813eaf13987aece8b9bf18449c37150527ce810dd5be8d7e5fab0e715dac541`.

Retained baseline source manifest unchanged. Target statement/owner and permitted-axiom checks pass. A new full kernel gate and exact post-build inventory passed.

Trials that built but failed the exact generated inventory check: 3. These do not count as accepted cuts.

Protected solution export hashes match original retained baseline: `{'Main': True}`.

Active proof-job wall time: 106.15 minutes. Elapsed wall time including recovery pauses: 106.15 minutes. Fresh proof publication run: `grh`.

Phase outcomes:

| Phase | Proposed commands | Accepted commands | Accepted compiled records | Status |
|---|---:|---:|---:|---|
| 01 grh/ordinary | 415 | 11 | 14 | passed unchanged full kernel gate |
| 01 grh/instances | 18 | 0 | 0 | stopped; last verified result retained |

Optional instance phase skipped; the verified ordinary cut is retained: not enough reserved time for rebuild and full gate

Restored/withdrawn command count: 422. The selected plan/provenance is in `grh/`; per-attempt directories retain each trial log and interrupted plan. A bound-withdrawn command is not claimed individually necessary. The readable `grh/accepted-commands.md` lists every new verified removal; `grh/command-outcomes.md` groups outcomes and gives named examples; `command-outcomes.json.gz` accounts for every proposal. Full logs, exports and receipts remain in the run directory.

| Phase | Final command outcome | Commands |
|---|---|---:|
| ordinary | withdrawn at search bound; necessity unproved | 395 |
| ordinary | accepted | 11 |
| ordinary | failed diagnostic batch or command; see exact trial | 9 |
| instances | optional phase not attempted within reserve | 18 |

### Nonvanishing

Result: `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary/candidate`. Source manifest SHA-256 `4de1078602bbbf7afcae30f945f0b31541cd292338f0b21ba9f767cdc58acad7`; gate SHA-256 `c35db52a4bde93a8ac1559426ab54d42746fb362466ecdabd36eebf7c364a947`.

Retained baseline source manifest unchanged. Target statement/owner and permitted-axiom checks pass. A new full kernel gate and exact post-build inventory passed.

Trials that built but failed the exact generated inventory check: 14. These do not count as accepted cuts.

No solution export is used for this scoped adapter; its fresh stock module replay is the kernel proof receipt.

Active proof-job wall time: 225.17 minutes. Elapsed wall time including recovery pauses: 267.98 minutes. Fresh proof publication run: `nonvanishing-resumed`.

Phase outcomes:

| Phase | Proposed commands | Accepted commands | Accepted compiled records | Status |
|---|---:|---:|---:|---|
| 01 nonvanishing/ordinary | 6571 | 0 | 0 | no newly verified publication |
| 01 nonvanishing/instances | 17 | 0 | 0 | stopped; last verified result retained |
| 02 nonvanishing-checkpoint/ordinary | 12 | 12 | 12 | passed unchanged full kernel gate |
| 03 nonvanishing-resumed/ordinary | 6559 | 26 | 26 | passed unchanged full kernel gate |
| 03 nonvanishing-resumed/instances | 17 | 0 | 0 | stopped; last verified result retained |
| 04 nonvanishing-instances/instances | 17 | 0 | 0 | no newly verified publication |

Restored/withdrawn command count: 6550. The selected plan/provenance is in `nonvanishing/`; per-attempt directories retain each trial log and interrupted plan. A bound-withdrawn command is not claimed individually necessary. The readable `nonvanishing/accepted-commands.md` lists every new verified removal; `nonvanishing/command-outcomes.md` groups outcomes and gives named examples; `command-outcomes.json.gz` accounts for every proposal. Full logs, exports and receipts remain in the run directory.

| Phase | Final command outcome | Commands |
|---|---|---:|
| ordinary | withdrawn at search bound; necessity unproved | 6481 |
| ordinary | failed module; command isolation unfinished | 52 |
| ordinary | accepted | 38 |
| instances | withdrawn at search bound; necessity unproved | 10 |
| instances | failed module; command isolation unfinished | 7 |

## Optional instance pass and cleanup correction

The separate Nonvanishing instance-only pass attempted all 17 eligible commands / 78 records together, then bisected failures. It used 9 rebuilds / 18.63 min and accepted 0 instance removals. The verified 38-command ordinary source remains the result. A surviving source command needs the removed `CRTChoice` deriving family; another proposed instance lives in a module with 2,593 root importers including itself. That branch reached its 600 s rebuild cap, and the remaining search stopped at its reserved publication boundary. Bound withdrawals are not necessity proofs.

A post-exit process-group signal during the final known budget stop reported PermissionError. The follow-up audit found no owned Lean/Lake/Stage 1 processes. A simple grandchild reproducer stopped cleanly, so the exact kernel group state at the original error is not retrospectively known. The final control fix suppresses permission denial only after the process table confirms no living group member; live or unknown groups remain errors. Reentrant stop handlers are ignored during cleanup. 37 mechanics tests and both pinned kernel fixtures pass after the fix (57.003 s/56.952 s). This control-only correction does not change any project source or proof gate; exact experimental runtimes remain preserved.

## Disk guard and checkpoint recovery

The initial Nonvanishing attempt was deliberately stopped at 19.1 GB free after a sharp host-wide decline. Sender/reason are recorded; this is separate from old task 48. Its 12 build/inventory-only commands were not published then. A later explicit checkpoint finalization rebuilt those exact classified commands and passed a fresh full kernel gate before continuation. The original retained baselines/cones were reused throughout. The resumed sweep adds an owned 26 GB stop threshold, leaving 11 GB for shutdown and delayed host-wide pressure above the 15 GB floor.

After all owned compiler jobs had stopped, macOS swap continued growing to 19 GB and free space was observed at 9.255 GB, below the required 15 GB floor. This is a recorded floor breach, not a claim of continuous compliance. Other jobs and system swap files were left untouched. The user subsequently reported reclaimed space; host free recovered above 42 GB before recovery. Failed candidate cleanup preserved 3,354 protected paths, including 2,962 setup files, and measured an immediate host-free change of +153,378,816 bytes. Host-wide changes cannot be assigned entirely to this job.

The two erasures were only tool-generated unpublished failed candidate copies, retaining protected paths and every original baseline/published result. Full receipts list the preserved paths. APFS allocated sizes are not physical space savings.

| Failed candidate scratch path | Host free before GB | After GB | Observed change bytes |
|---|---:|---:|---:|
| `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/ordinary/candidate` | 19.108561 | 19.26194 | 153378816 |
| `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-sweep/instances/candidate` | 31.413314 | 31.762649 | 349335552 |

The first resumed classification stopped before a build because one old cached-inventory path was unavailable. The 16 remaining follow-up modules alone had only 126 comparable records, so that refresh also correctly stopped. Adding eight older bounded-run modules produced 544 comparable records across 24 modules. The new seeded check has 188/200 command-range agreements, plus 178/200 outside-cone agreements; the original 40-module sample evidence remains preserved. No source inventory elaboration or baseline build was used as a fallback.

## Bounds, signals and evidence

GRH initial budget 10,800 s / cap 32; Nonvanishing uses the remaining block time (max 21,600 s) and a cumulative cap 128 across its interrupted attempt, checkpoint finalization and resumed sweep, with a final rebuild slot reserved. An optional final instance-only pass uses at most 32 rebuilds within that cumulative cap, at most one remaining hour, 600 s candidate/final rebuilds and 1,200 s for the same complete gate, based on measured ~12 min replay time. It starts only with 55 min heavy time and 30 GB free, and keeps the 26 GB stop threshold. Initial rebuild limits 1,800 s / 3,600 s; resumed Nonvanishing uses measured 1,800 s candidate/final rebuild bounds, with the 2,700 s gate unchanged. The overall block deadline is 23:43 CET, with 30 min reserved for finalization. A rebuild attempt may contain several Lake module batches. Successful builds finish completely. Known fatal compiler diagnostics allow stopping remaining independent build work; controlled-stop receipts distinguish that from unknown signals.

GRH started on an earlier Python snapshot; its exact hash-matched source is preserved under `grh-source-snapshot` and recorded in `grh-runtime-source-reference.json`. The evidence includes `grh/git-source-binding.json`: 20/21 runtime files match Git versions, and the exact remaining sweep file is included as `grh/runtime-sweep.py.txt`. All 22 files for each Nonvanishing attempt match Git versions. A separate owned known-error sentry records controlled build stops. Nonvanishing/future runs use the tested `build_capture.py` control. No gate/helper weakening: `gate-invariance.json` checks existing adapter gate/replay/compare/index methods, exact inventory checking, Native.lean, counter, core and runtime. The two published inputs are independent of any later failed candidate. For example, resumed Nonvanishing trial 24 compiled but moved the generated `balancedInput.congr_simp` canonical owner from `PositiveBalancedAdmission` to `PositiveHighBound`. The unchanged inventory gate rejected that ownership migration; it was not normalized away to accept the cut.

The old Nonvanishing task 48 SIGTERM sender cannot be reliably recovered. Pueue Killed means any signal; no matching resource guard, daemon restart, sending tool call or shell command was found. No defensible named sender can be identified. The old probe and all daemons remain unrestarted. See [SIGTERM investigation](../evidence/sweep-2026-12-02/SIGTERM.md). New controlled compiler-failure stops are separately recorded and have known senders/reasons.

## Reproduce

See [Stage 1 sweep commands](../../stage1/README.md#full-compiled-range-sweep-opt-in). Requested project flags and retained paths are in the evidence `spec.json` files; actual deadline-clamped arguments and observed resources are in each `job.json`; classifications bind the original baseline, frozen cone and accepted input. Reconstruct an exact accepted source from its baseline and `plan.json.gz`; bounded search timing may select a different subset on a different machine. Kernel tier is explicit; full Comparator is a separate small Linux fixture tier.

Control/raw evidence: `${HOME}/stage1-runs/sweep-1202`. No allocated-size cap is used: APFS directory sizes double-count shared clone blocks. Free-space changes are host-wide observations, not exact attribution to this job.

## Validation and CI

Local 37 planner/mechanics tests passed, including UTF-16/range/wrapper boundaries, generated-family records, resolved-input protection and real signal/process-group tests. Local kernel/stream suites passed both Lean pins before the final fail-fast additions (184.988 s/252.566 s); the new sweep/restoration fixture also independently passed both. The later checkpoint acceptance/rejection fixture passed both pins after the finalization change (47.679 s/57.459 s). The final instance-only selector fixture also passed both pins (58.134 s/54.034 s). Final hosted kernel/full/stream checks are authoritative on PR B; the workflow has an 18 runner-minute timeout sum (2+8+8), this block is limited to 30 runner minutes and the user confirmed free quota/$0 spending limit. No paid resources or merge. [Branch workflow runs](https://github.com/obartra/proof-reducer/actions/workflows/stage1-fixtures.yml?query=branch%3Acodex%2Fstage1-full-sweep) and the final PR description carry the hosted result; raw timing/limit receipts remain in the control directory.
