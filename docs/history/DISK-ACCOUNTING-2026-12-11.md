# Disk accounting, 2026-12-11

Measured 2026-12-11T09:14:10.194973+00:00. **No retained payload or production scratch was erased.** GB are decimal; RSS uses GiB. Paths below are relative to the ProofReducer volume; `${RUN_ROOT}` is `stage1-runs/v02x-1211`.

## Real free-space changes

| Sample | Internal free GB | External container free GB |
|---|---:|---:|
| Previous block start | 121.863 | 296.161 |
| Previous block end | 105.290 | 203.564 |
| Current measurement | 102.967 | 196.140 |

The previous block lost **16.573 GB internally and 92.597 GB externally**. The external container is 700 GB and shares free space with its other volume. Folder allocations below count APFS clone blocks again; they cannot be added to predict physical space recovered.

## What grew

Nearly all visible file growth occurred in `stage1-runs/v02-1210`: 151.317 GB logical / 157.580 GB allocated. It was intentionally omitted from the first scan while it was being created. Outside it, the old inventory grew only about 0.119 GB allocated, mostly filesystem metadata; the large archive and earlier Stage 1/2 trees did not grow materially. This is directory accounting, not exclusive physical attribution.

| Previous block directory | Logical GB | Allocated GB | What it holds |
|---|---:|---:|---|
| `release-staging` | 0.026 | 0.026 | Sanitized result evidence staging |
| `metadata-venv` | 0.026 | 0.034 | CFF validation environment |
| `source` | 0.174 | 0.193 | Public source worktree |
| `outreach-rh-input` | 0.041 | 0.043 | Records, logs or metadata |
| `release-assets` | 0.002 | 0.002 | Eleven compressed evidence bundles and checksums |
| `comparison` | 18.561 | 19.463 | Batteries/zeta comparison clones, leaner builds and its failed deletion outputs |
| `tmp` | 27.770 | 28.055 | Five-pin fixture workspaces, generic compiled readers and per-command helper caches |
| `outreach` | 96.467 | 101.424 | Sard report, first trim, corrective trim and failed RH baseline, with separate built dependency trees; all records retained |
| `toolchains` | 7.980 | 8.070 | 4.36.0/4.37.0-rc1 installed SDKs plus installer archives |

Saved serial-job snapshots give these real volume-free changes. They include other writers during the interval, so they are not exclusive process costs:

| Interval | External free-space loss GB | Internal free-space loss GB |
|---|---:|---:|
| SardMoreira:report | 9.930 | 0.490 |
| SardMoreira:trim | 11.398 | 0.442 |
| riemann-hypothesis:report | 20.607 | 0.759 |
| SardMoreira corrective trim | 12.787 | -0.097 |

Those four intervals total **54.722 GB** externally. The other **37.876 GB** spans fixture/certification work, comparison work, SDK installation and other writes. Repeated generic stream-reader programs account for a large part of test scratch: the proposal identifies 544 paths with only 20 distinct SHA-256 values. Hard links are deduplicated in the proposal totals below.

### Internal disk limitation

16.903 GB of the internal loss had already occurred before the first Sard outreach command started; net free space between that first-start sample and the previous block end regained 0.330 GB, including the gaps between commands. The four command intervals themselves lost 1.595 GB internally. No before-per-directory internal snapshot exists, so the entire 16.573 GB cannot honestly be assigned to a writer. Current footprints are: swap allocation 9.664 GB (8.418 GB used at the snapshot), user temporary/cache tree 152.844 GB, application caches 18.257 GB, generic home caches 3.830 GB, and internal SDK/work directory 7.310 GB. The latter SDKs predate this block. `${HOME}/.elan` is absent.

Birth/mtime cohorts show browser, application-update, Python-cache and test-temp writes, but copied files can preserve timestamps and deleted/swap data cannot be reconstructed from a current scan. These are not causal growth totals. The private `internal-growth.json` records all measured cohorts; three OS-update snapshots exist, with no measured per-snapshot reclaimable size. No application data, swap or snapshot erase is proposed.

## Full inventory

The frozen scan totals **15,405,950 files, 1,508.507 GB logical and 1,553.757 GB allocated references**. 154 inaccessible/exception entries are recorded separately. The changing current block is excluded from that frozen walk and measured separately: 7.384 GB allocated; its new shared compiler cache is 0.632 GB allocated. These allocated values are not physical additions. `${HOME}/stage1-runs` is a symlink to the external tree, not another internal copy; no internal `stage1-runs.internal-*` or `stage2-runs` original remains.

| Group | Logical GB | Allocated GB | Dependencies / regeneration |
|---|---:|---:|---|
| Legacy partial / cold / cache tree; retain pending role audit | 7.080 | 7.180 | Original partial native copies and cold SDK/cache data; not content-certified interchangeable. |
| Shared or per-run caches; rebuildable, retained | 22.815 | 23.324 | Direct content/helper caches. Compiled Mathlib copies are also inside the workspace groups. |
| Superseded workspaces / scratch / records (proposal split below) | 766.599 | 789.297 | Includes dependency copies inside old workspaces. Only exact allowlists below are proposed; records remain. |
| Published reproduction / protected | 357.134 | 368.847 | Current results/baselines, public Git common repository and evidence. Keep; full rebuilds range from minutes to hours. Original receipts are not regenerated. |
| OS metadata; no proposal | 10.493 | 10.527 | Spotlight/filesystem metadata; outside project cleanup. |
| RH archive shelved work (includes resumable baseline) | 344.386 | 354.581 | Baseline cache, intermediate archive builds and checkpoints; A005 also appears in the protected group. See archive table. |
| Other external data; not ours to erase | 0.000 | 0.000 | No erase proposal. |

The following list covers every top-level project/run group, including the previously omitted archive and Stage 2 work. Sub-workspace proposals are listed in the evidence JSON; the full directory manifest is retained privately with its hash.

| Directory | Logical GB | Allocated GB | Role |
|---|---:|---:|---|
| `cold-2026-11-30` | 4.124 | 4.168 | contains protected baselines/current results |
| `cold-2026-11-30/lean-4.33.1-darwin_aarch64` | 2.832 | 2.874 | contains protected baselines/current results |
| `cold-2026-11-30/proof-reducer-jobs` | 0.646 | 0.647 | superseded work / scratch / retained records |
| `cold-2026-11-30/proof-reducer-miner` | 0.646 | 0.647 | superseded work / scratch / retained records |
| `proof-reducer` | 11.052 | 11.526 | superseded work / scratch / retained records |
| `proof-reducer/cache` | 5.263 | 5.638 | superseded work / scratch / retained records |
| `proof-reducer/cache-sample` | 0.021 | 0.021 | superseded work / scratch / retained records |
| `proof-reducer/cap-retry-extractions` | 0.008 | 0.008 | superseded work / scratch / retained records |
| `proof-reducer/cap-retry-pilot-50` | 0.000 | 0.000 | superseded work / scratch / retained records |
| `proof-reducer/cap-retry-pilot-50-replay` | 0.000 | 0.000 | superseded work / scratch / retained records |
| `proof-reducer/cap-retry-pilot-50-shared-replay` | 0.000 | 0.000 | superseded work / scratch / retained records |
| `proof-reducer/compiled-cost-50` | 1.080 | 1.101 | superseded work / scratch / retained records |
| `proof-reducer/compiled-extractions` | 0.200 | 0.217 | superseded work / scratch / retained records |
| `proof-reducer/dev-source-round4-20` | 0.019 | 0.019 | superseded work / scratch / retained records |
| `proof-reducer/dev-source-round4-replay` | 0.018 | 0.019 | superseded work / scratch / retained records |
| `proof-reducer/dev-tier-100-round3` | 0.508 | 0.519 | superseded work / scratch / retained records |
| `proof-reducer/dev-tier-150-round3` | 0.001 | 0.001 | superseded work / scratch / retained records |
| `proof-reducer/dev-tier-200-first` | 0.077 | 0.082 | superseded work / scratch / retained records |
| `proof-reducer/dev-tier-200-first-fixtures` | 0.000 | 0.000 | superseded work / scratch / retained records |
| `proof-reducer/dev-tier-200-module-data` | 0.086 | 0.091 | superseded work / scratch / retained records |
| `proof-reducer/dev-tier-200-pipeline` | 0.769 | 0.778 | superseded work / scratch / retained records |
| `proof-reducer/dev-tier-200-stream` | 0.080 | 0.085 | superseded work / scratch / retained records |
| `proof-reducer/graph` | 2.503 | 2.522 | superseded work / scratch / retained records |
| `proof-reducer/stage1-migration-20261206` | 0.421 | 0.422 | superseded work / scratch / retained records |
| `stage1-runs` | 1,351.596 | 1,392.156 | contains protected baselines/current results |
| `stage1-runs/expected-f-1204` | 32.929 | 34.456 | superseded work / scratch / retained records |
| `stage1-runs/finish-a-1203` | 111.068 | 114.325 | superseded work / scratch / retained records |
| `stage1-runs/followup-1202` | 59.173 | 60.246 | superseded work / scratch / retained records |
| `stage1-runs/generated-g-1204` | 53.753 | 55.445 | contains protected baselines/current results |
| `stage1-runs/overnight-1201` | 75.936 | 78.007 | contains protected baselines/current results |
| `stage1-runs/reference-1202` | 122.930 | 124.553 | contains protected baselines/current results |
| `stage1-runs/relax-e-1203` | 90.718 | 93.383 | superseded work / scratch / retained records |
| `stage1-runs/rh-archive-1207` | 225.061 | 232.381 | shelved archive; preserve checkpoints |
| `stage1-runs/rh-archive-1208` | 111.229 | 113.855 | shelved archive; preserve checkpoints |
| `stage1-runs/rh-archive-1209` | 111.340 | 113.967 | shelved archive; preserve checkpoints |
| `stage1-runs/rh-archive-1210` | 3.146 | 3.250 | shelved archive; preserve checkpoints |
| `stage1-runs/rh-archive-1211` | 1.404 | 1.414 | shelved archive; preserve checkpoints |
| `stage1-runs/rh-archive-1212` | 1.697 | 1.773 | shelved archive; preserve checkpoints |
| `stage1-runs/sweep-1202` | 85.252 | 86.808 | superseded work / scratch / retained records |
| `stage1-runs/v01-release-1213` | 0.450 | 0.473 | contains protected baselines/current results |
| `stage1-runs/v01-release-final-1213` | 5.959 | 6.133 | contains protected baselines/current results |
| `stage1-runs/v01-validation-1213` | 108.060 | 113.917 | contains protected baselines/current results |
| `stage1-runs/v011-cleanup-1210` | 0.173 | 0.192 | contains protected baselines/current results |
| `stage1-runs/v02-1210` | 151.317 | 157.580 | contains protected baselines/current results |
| `stage2-runs` | 131.241 | 135.380 | contains protected baselines/current results |
| `stage2-runs/continue-s2-1205` | 0.079 | 0.079 | superseded work / scratch / retained records |
| `stage2-runs/fold-s2-1205` | 123.517 | 127.654 | contains protected baselines/current results |
| `stage2-runs/measure-1205` | 7.645 | 7.648 | superseded work / scratch / retained records |

## Compiler and Mathlib copies

| Pin | Mathlib tree/remnant paths | Logical GB | Allocated GB | Current need / rebuild cost |
|---|---:|---:|---:|---|
| leanprover/lean4:v4.33.0-rc2 | 7 | 50.321 | 53.275 | Zeta23 and kernel fixtures. Cache restores take minutes; source rebuild can take hours. |
| leanprover/lean4:v4.33.1 | 4 | 28.759 | 30.449 | Shelved archive / A005; cache restore estimated 1–4 h if unavailable locally; cold original-package build sample extrapolates to 973.5 sequential h. |
| leanprover/lean4:v4.34.1 | 26 | 190.466 | 201.748 | Nonvanishing/Stage 2 and fixtures; retain a working pin. |
| leanprover/lean4:v4.35.0 | 15 | 95.879 | 102.072 | GRH, Batteries, Stage 2/full fixtures; retain a working pin. |
| leanprover/lean4:v4.36.0 | 9 | 62.625 | 66.634 | SardMoreira and fixtures; retain a working pin. |
| leanprover/lean4:v4.37.0-rc1 | 1 | 10.571 | 10.868 | Community RH and fixtures; release candidate. |
| unknown | 42 | 3.682 | 4.683 | 42 partial preserved-workspace-record trees lack the package pin file; these are not 42 complete working caches. Records are excluded from every ordinary erase set. |

These Mathlib figures are included in the workspace groups above, not additional usage. Different revisions at the same compiler pin remain source/lock bound. Content-addressed downloads can be shared; mutable build trees must remain isolated or COW-cloned.

| Installed SDK | Allocated GB | What needs it |
|---|---:|---|
| `cold-2026-11-30/lean-4.33.1-darwin_aarch64` | 2.874 | Shelved archive and A005 |
| `stage1-runs/v02-1210/toolchains/lean-4.37.0-rc1-darwin_aarch64` | 3.497 | Current compiler fixture / published corpus pin |
| `stage1-runs/v02-1210/toolchains/lean-4.36.0-darwin_aarch64` | 3.245 | Current compiler fixture / published corpus pin |
| `stage1-runs/v01-validation-1213/lean-4.33.0-rc2-darwin_aarch64` | 2.867 | Current compiler fixture / published corpus pin |
| `${HOME}/Documents/Codex/2026-11-30/new-chat/work/lean-4.34.1-darwin_aarch64` | 2.904 | Current fixtures and Nonvanishing |
| `${HOME}/Documents/Codex/2026-11-30/new-chat/work/lean-4.35.0-darwin_aarch64` | 2.956 | Current fixtures, GRH and Batteries |

No installed SDK pin is wholly unneeded once published-result reproduction and shelved A005 are included. SDK installers are duplicates: official archives can be downloaded and SHA-256 verified again, usually within 1–10 minutes (network-dependent estimate). The leaner source’s 4.30.0-rc2 declaration does not imply that another SDK was installed.

## Shelved RH archive

All archive roots together: **453.876 GB logical / 466.639 GB allocated references**. Named records/checkpoints/evidence/log trees total **14.015 GB logical / 14.327 GB allocated**, including generated tools stored in those trees. Root-level metadata is retained too.

| Archive directory | Logical GB | Allocated GB | Resume dependency |
|---|---:|---:|---|
| `stage1-runs/rh-archive-1207` | 225.061 | 232.381 | Keep original baseline-cache, source/cache manifests and kernel database; closure-project is a separate superseded build. |
| `stage1-runs/rh-archive-1208` | 111.229 | 113.855 | A002 is superseded by A005. |
| `stage1-runs/rh-archive-1209` | 111.340 | 113.967 | Keep published A005, its 93 rebuilt replay receipts and all gates. |
| `stage1-runs/rh-archive-1210` | 3.146 | 3.250 | Keep scheduler/runtimes, plans, receipts, logs and failure evidence; no queued work is authorized. |
| `stage1-runs/rh-archive-1211` | 1.404 | 1.414 | Keep scheduler/runtimes, plans, receipts, logs and failure evidence; no queued work is authorized. |
| `stage1-runs/rh-archive-1212` | 1.697 | 1.773 | Keep scheduler/runtimes, plans, receipts, logs and failure evidence; no queued work is authorized. |

The authoritative read-only database has **8,171 / 146,440** replayed modules; 138,269 remain. Nothing was resumed. To resume later, retain the exact 4.33.1 SDK, Mathlib `0df444a`, `rh-archive-1207/baseline-cache`, the original kernel SQLite database, cone/module identities, immutable v10 runtime and launchd configuration. Check the external UUID/ownership, free-space/RSS guards and the vnode-table setting before starting. A005 stays at **rebuilt-kernel**, not accepted kernel, while unchanged-module replay is pending.

At the previous late-module rate of 67 modules/hour, remaining replay alone would take about 86 days of continuous one-worker time; this is a conditional estimate, not a running ETA. If the baseline cache were removed, cache restoration would be required first (estimated 1–4 h, not freshly measured). A cold source build is estimated at 973.5 sequential h from the historical 17,276-module / 96 h sample. The proposal does **not** remove that retained baseline or A005. [Paused status and exact resume commands](STAGE1-RH-ARCHIVE-STATUS.md).

## Erase proposal — no execution

All sets require Os’s explicit `erase`. They preserve source, current results, verified baselines, caches/records unless a named exception below says otherwise. Kept setup state and symlinks were audited; referenced older workspaces are held back. The v2 allowlist additionally excludes every preserved-workspace-record subtree.

| Tier / set | Paths | Unique inode allocation upper GB | Scope / regeneration cost |
|---|---:|---:|---|
| S0-E001-E007 | 27,841 | 1.339 | The previous exact seven sets: duplicate unpublished exports, finished venv, installer and selected compiled scratch; published Git common repository excluded. Recreate exports/venv in minutes. |
| R3-generic-reader-evidence-cache-exception | 544 | 28.528 | Explicit evidence/cache exception: generic stream-reader C/program/cache products in finished test tmp trees only. Keep Lean source, source identities, SDKs, all logs/receipts, target/proof exports and provenance. Recompile roughly 1–3 min per variant; exact binary bytes can depend on the host linker. |
| S1-superseded-root-build-payload | 37,368 | 3.150 | Unreferenced superseded root build output only; source, setup, trace, cache and every audit record stay. Rebuild cost varies: minutes for fixtures, up to hours for large Nonvanishing cohorts. |
| R1-obsolete-setup-exception | 67,035 | 262.455 | Explicit exception to prior setup retention: exact obsolete, unpublished, unreferenced setup files only. Re-elaboration would regenerate them, potentially hours; no current result is permitted to depend on them. |
| H1-archive-superseded-build | 1,579,291 | 204.876 | Compiled output from closure-project/A002 and finished archive fixtures; keep baseline-cache, published A005, setup and all checkpoints/receipts. Resuming baseline replay does not need these superseded outputs. |
| R2-unneeded-Mathlib-build-copies | 3,587,468 | 208.139 | Unreferenced superseded unpacked Mathlib build payload; source/Git/lock, setup and records remain. Restore by pinned cache in minutes, or source build in hours. Canonical/current copies stay. |
| S2-duplicate-sdk-installers | 2 | 1.327 | 4.36.0 and 4.37.0-rc1 tar.zst files only; installed SDKs and download hashes stay. Redownload estimated 1–10 min. |

**Tier totals, allocated upper bounds only:** safe 5.816 GB; shelved work 204.876 GB; rebuildable 499.121 GB. Overlapping paths and hard links are counted once. **Shared APFS clone extents are not deduplicated: actual free-space gain is unknown, can be near zero for a large clone set, and must be measured before/after each approved erase. These totals are not promised free space.**

R1 requires a setup exception, R2 a cache exception, and R3 an evidence/cache exception. Existing “keep every evidence/cache child” protection remains in force. R3 is not included in ordinary automatic scratch cleanup. Current matching readers have been COW-copied and hash-verified into the stable shared cache; one untested 4.33.0 release alias is retained under a non-cache quarantine name. No old reader was removed.

### Why some apparently old workspaces stay

The audit read and SHA-256 recorded **11,751 setup files / 57.240 GB** from baselines and current/published results. Some setup state names historical internal paths; even dangling historical names are treated as holds after mapping the old aliases to the drive. In particular, the Nonvanishing Stage 2 scale workspace and older Stage 1 recovery/sweep workspaces are referenced. Removing a whole “old attempt” without this check could force a rebuild. Full hold counts are in the evidence JSON.

## Growth controls

- Production commands use one stable shared compiler cache. Namespace: exact pin + compiler commit + OS/architecture; readers also bind their source hash. Pinned content downloads are shared. Exact verified baselines can seed new workspaces by APFS COW; source identity, gate and compiled artifact hashes are checked, then all new baseline gates rerun. Mutable build trees are not shared.
- Default per-run cap: 100,000,000,000 bytes of maximum observed real volume-free decline, including shared caches and other writers. Admissions reserve estimated writes plus shutdown reserve; nested supervisors inherit it. Original start/high-water samples survive resume. `report.json.storage.cap` records the metric and limit. Other writers can cause conservative early stops.
- Absolute floors remain 15 GB internal / 60 GB external plus shutdown reserves; hard RSS remains 36 GiB. No allocated folder-size cap is used.
- Baseline phases have a cumulative six-hour limit within the default twelve-hour command.
- Finished-run cleanup writes a proposal by default. An explicit `--erase-finished-scratch` flag is required to reap unreferenced unpublished build payload after a run; it does not erase source, setup, caches, records or current links. The flag was not used in this block.

## Audit files

[Exact measured bytes, proposal sub-workspaces and hashes](../evidence/disk-accounting-2026-12-11.json). The private allowlists are below; do not use the preserved unfiltered v1 files for erasure.

| Private file under `${RUN_ROOT}` | Bytes | SHA-256 |
|---|---:|---|
| `inventory-directories.jsonl.gz` | 12,706,024 | `3e2dcc394611ab132f8787d6f723ea8a99f1838a6948bc7164979f9e1d297cd3` |
| `inventory-links.json` | 919,025 | `b90a2b40bd8c90df1071cc6c87b27a8fb4f26d06f0d360d0d1a763746f022d0a` |
| `inventory-pins.json` | 627,919 | `4703dbcbb21bc89a0bdc5089af86f08f30cfc5f2457f7c85e4e3ab844c7d09c1` |
| `setup-reference-audit.json` | 3,582,227 | `effbd5bbe3036259f94f972cd8ea5a5dfe88ad82c78d421d1690dabff6bc8146` |
| `erase-proposal-v2-files.jsonl.gz` | 148,870,101 | `8269dbd12ff6eca3b79b2051830e488152ec67c086411537ed2eff190d121046` |
| `helper-erase-proposal-files.jsonl.gz` | 17,320 | `4a6f3fefe8c63d638307e0da3b774eba97aaa8ed1fcdaf613f6a3e284c4a01fd` |
| `proposal-union.json` | 1,667 | `75edfde1cf9b5563697773a656c0c4d949dd8f412ba8bf79f2bfc937900cd237` |
| `growth-intervals.json` | 912 | `fc6691b25daeb0e2effd3936d7c633314bcd6ed081664338a4c62207cb0f57ef` |
| `internal-inventory.json` | 89,406 | `eb5e43314c0024ea9ea7d984df7adb95a2a9899a0b27c91e46dc7b2e38f30d8a` |
| `internal-growth.json` | 1,147,225 | `49e2b1cd6d6c4020646e41da594add657297146fdcaeecceefa4be7f240d9a94` |

No approved erase has occurred, so the measured erase gain for this block is **0 bytes**.

## Subsequent approved cleanup

Os later authorized the proposed tiers and permanent retirement of the raw
archive work. The [completed erase report](ERASE-2026-12-11.md) supersedes
the proposal-only status above and records real free space per set. This
original morning inventory remains an unchanged measurement snapshot.
