# Eight-hour Stage 1 work block, 2026-12-01

Branch `stage1-trimmer`, PR #6 remains draft and unmerged. Code at `238bf52` passed kernel, stream and full Comparator fixture CI on Lean 4.34.1 and 4.35.0. All later commits are documentation. Cost $0; seven Actions dispatches consumed 57 conservatively rounded runner minutes of the 60-minute ceiling.

## Storage and erases

The original run tree was moved from Documents to `${HOME}/stage1-runs/overnight-1201` by a verified same-volume rename, not a second copy: 944,850 entries matched. The destination is outside iCloud/File Provider roots and has no ubiquitous metadata. Compiler installations remain read-only in Documents. Directory allocated sizes repeatedly count shared APFS clone blocks; actual volume free space is the governing measurement. The final user rule supersedes all earlier allocated-size caps: internal free must remain above 15 GB.

| Approved erase | Allocated bytes removed | Observed actual volume free, before → after |
| --- | ---: | --- |
| Stopped `grh-m1-bounded/work/.lake/build` and eight dependency build trees | 17,065,267,200 | 7,170,621,440 → 7,122,878,464 |
| Stopped `grh-m1-bounded/work/.lake/config` | 1,503,232 | 26,403,729,408 → 26,403,729,408 |
| Failed tool scratch `fixture-refine/candidate` | 110,592 | +122,880 bytes observed |
| Failed `grh-m1-live/work/.lake/build`, root only | 95,952,896 | 36,449,718,272 → 36,519,055,360 |
| Old `nonvanishing-m1/work`, after closure kernel gate and independent promotion | 25,970,405,376 | 28,589,764,608 → 28,718,505,984 |
| Failed extended Nonvanishing candidate's unprotected scratch; 3,354 protected paths retained | 12,017,876,992 | 49,888,915,456 → 50,231,898,112 |

All run paths in that table are relative to the relocated run root. The first erase occurred under the original Documents prefix; its receipt preserves the exact original path. Dependency build paths for the first row are `work/.lake/packages/{mathlib,plausible,proofwidgets,batteries,aesop,importGraph,LeanSearchClient,Qq}/.lake/build`. Actual free changes include concurrent host activity; removing shared clone extents may free little physical space. In particular, the first erase coincided with a net decrease of 47,742,976 free bytes and did not recover 17 GB physically. All 169 nested evidence/log/receipt/provenance paths were held before retiring the old Nonvanishing workspace. No retained baseline setup JSON was manually deleted. Failed `grh-m1-live` dependency build caches remain.

The private backup was independently verified on the external physical SanDisk at `${RUN_VOLUME}/internal-archive-backup-20261201`, UUID `01AD14CE-3AFF-45CA-86D4-AEEB6D9F2506`. Verification covered 248,660 files, 43,512,276,898 logical bytes, path sets, per-file hashes, metadata and access lists. Only then was `${HOME}/storage-audits/sandisk-migration-2026-11-27/internal-archive-backup` retired. **Actual free rose from 19,959,656,448 to 63,725,658,112 bytes: +43,766,001,664 bytes.** Every other audit file was preserved; 2,643 other audit files hash-matched before/after. Manifests and receipts live outside the retired folder. The cited public Lean tarball SHA `9631b4f020199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc` and cache source are documented, but cannot restore these private Hall/gogetink files.

The new floor was armed after the original emergency; before it, host pressure had already reduced free space to 1,821,843,456 bytes and heavy builds were held. The minimum recorded after the new policy was **16,124,600,320 bytes**, observed by the backup copy's guard. Unrelated ekko/bounty work continued as instructed.

## Proof results

The accepted core results and before/after tables are in [NONVANISHING-RESULTS.md](../evidence/workblock-2026-12-01/NONVANISHING-RESULTS.md) and [GRH-RESULTS.md](../evidence/workblock-2026-12-01/GRH-RESULTS.md). Each separates closure and whole-package scope and module/declaration reductions. Whole original Nonvanishing declaration count is unknown because outside-closure modules were unbuilt; 52,554 declarations were known in the closure. It is not reported as zero.

The module pass uses the import graph before declaration cones, records `outside-closure` provenance, and preserves the exact gate. Candidate workspaces use warm APFS clones including `.lake/build` and setup state. Large closures default to stream mode above a configurable 256 local modules. Phase budgets, bounded source inventories, restore/bisect handling and verified fallback prevent a slow cone from consuming the entire run. Fixtures remove unrelated unbuilt modules and pass the kernel gate. Full Comparator fixtures passed separately on CI; the two large cases used their authorized kernel tier.

Core Nonvanishing accepted 186,385 outside-closure physical source-file removals and two declaration removals (11 lines, 143 tokens). Its closure is 2,924 files. Readable GRH accepted one outside-closure module removal (five declarations, 11 lines, 35 tokens); ten complete declaration inventories found no safe further deletion. This is a real near-zero attempt with a fresh module-pass kernel replay, not an unsuccessful timeout reported as proof success.

The extended Nonvanishing search completed all 24 selected inventories and proposed four removals, including the two already accepted. The two extra proposals did not produce an accepted improvement: removing `fixedSecondMode` left source references and failed compilation; removing `secondMaskQuotient_norm` triggered a wide dependent rebuild that reached its 900-second phase cap. After restoration, the remaining candidate's complete 3,635-file source manifest exactly equaled the already kernel-verified two-declaration result. The duplicate rebuild was stopped at the tool checkpoint, and the canonical best result was retained. No edited candidate bypassed a gate.

That extended run published its verified baseline fallback, not a new successful deletion result. Its provenance records all four proposals rolled back in that fallback; the canonical accepted result still has two removed and zero restored. The raw build receipts retain the individual failure causes. Extension receipt wall was 2,062.898 seconds (actual queue wall 2,073.606), peak RSS 9,507,831,808 bytes (8.85 GiB), peak candidate allocation 23,843,627,008 bytes, peak observed volume decrease 1,318,252,544 bytes, and minimum free 49,878,134,784 bytes. Scratch cleanup preserved every log/setup/evidence path and recovered 342,982,656 observed free bytes.

## CI and stretch

[Actions run 46742963505](https://github.com/obartra/proof-reducer-dev/actions/runs/46742963505) passed kernel/full/stream fixtures on both compiler versions at `238bf52`. Actions works through the local CLI. The billing API and private connector returned 404 for credential access, not an Actions-disabled setting. Os confirmed free quota or a $0 spending limit. No setting change or further paid run is needed.

The optional compact baseline build was stopped without an accepted kernel gate: most root sources differed from the readable build, leaving over 760 rebuild steps when the remaining window could no longer fit a cold build plus the measured proof gate. Source, partial builds and all logs remain. The verified readable GRH is the fallback; there is no compact trim result.

The [stream profile](../evidence/workblock-2026-12-01/GRH-STREAM-PROFILE.md) identified native reader startup/batch work as dominant. An isolated change to two reader limits halved launches from 98 to 49, matched all 219,982 keys/owners on 11,779 modules, and reduced steady index time from 416.112 to 269.446 seconds (35.2%), with peak RSS 1.99 GiB. Production source is unchanged. The reviewable proposal patch is retained for later CI/helper-version validation; no untested production default was shipped. A SQLite-only follow-up matched every key/owner with 1,024/4,096-key frontier batches. The 4,096-key query reduced this phase from 30.909/31.919 to 23.863 seconds, with 0.51 GiB peak RSS. Production frontier defaults are also unchanged.

External consolidation is blocked by unfinished saved-native restoration: the drive has two physical data partitions and seven APFS volumes, including three temporary migration/control volumes holding needed image/evidence. Exactly 116,331,659,434 logical bytes of native restore plus independent verification remain. The native-restore target passed a fresh read-only filesystem check / exit 0; the saved source remains read-only. No partition was erased or resized. Complete and accept that restore before consolidating; retain the temporary volumes until then.

## Outstanding decisions

- Schedule a separate cold-build window or supply an already verified compact baseline for compact trimming.
- Consider the measured reader-bounds proposal with a fresh CI allowance and corresponding helper validation.
- Finish and verify the external saved-native restore before removing migration volumes or consolidating partitions.

## Inventory and final checks

The [complete directory inventory](../evidence/workblock-2026-12-01/INVENTORY-FINAL.md) records every top-level directory and all workblock subdirectories at 02:54 CET. Top-level allocated totals sum to 242205790208 bytes, counting shared APFS extents repeatedly. Internal volume free was 50064953344 bytes. Workblock subdirectory sizes are already included in the workblock row and must not be added again. Within each row hardlinks are counted once; the historical 23:53 scan counted path names separately.

The internal proof directory continued growing because the resumed proof trials, warm clones and profile workspaces remain under the user's requested internal `stage1-runs` location. The private backup is separately on the external physical SanDisk, and its old internal path is absent. Both real output allocation and shared-clone accounting affect directory totals. Free space fell from 63.73 GB immediately after backup retirement to about 50.1 GB while proof jobs and unrelated user work continued; the 242.2 GB summed allocation is not that physical change.

Both retained closed source manifests match their stored identities. The protected original GRH still matches all 160,370 saved metadata entries. No further heavy job is queued by this worker. The block closed at 03:10 CET with 50,093,953,024 internal bytes free (50.09 GB). All owned heavy jobs and observers are stopped; the owned queue is paused. Accepted source hashes still match, the backup remains on the external physical volume, and the old internal payload is absent. Other user jobs were untouched.

RSS measurement: command receipts sample child process trees every 0.2 seconds; whole-driver-family observer samples run every 10 seconds where tracked. Reported command peaks are receipt maxima. The separate observer record is retained as `rss-whole-job-samples.json`; its largest family sample was 12,232,228,864 bytes (11.39 GiB) during the stopped compact build. No recorded measurement approached the 36 GiB budget. Disk peaks are observed volume decreases, which include unrelated host activity; allocated candidate sizes count shared APFS blocks repeatedly.
