# SanDisk migration — 2026-12-06

The verified drive copy is active. `~/stage1-runs` points to `${RUN_VOLUME}/stage1-runs`; the original tree is `${HOME}/stage1-runs.internal-20261206`. The original `${HOME}/stage2-runs` remains intact. Active Stage 2 launches select `${RUN_VOLUME}/stage2-runs` and require this mounted UUID: `D0DCBEDE-E931-47B9-8A61-95E5E535EC06`. No internal payload was erased.

Owners are enabled. Existing own folders (216,652 entries) and all copied entries (6,287,656) are `os:staff`; no chown was needed. The 19 cable-log events were reviewed: five iPhone events and fourteen MagSafe power events; none involved this drive. the maintainer's acceptance rule treats the stopped one-hour validation as PASS. The original validation receipt is unchanged.

| Copied tree | Regular files | Logical bytes |
| --- | ---: | ---: |
| `${RUN_VOLUME}/stage1-runs` | 5,241,934 | 631,760,648,020 |
| `${RUN_VOLUME}/stage2-runs` | 715,329 | 62,020,198,200 |

All 5,957,263 regular files were independently SHA-256 verified, including 5,328,413 destination APFS clones with separate inodes. All 447 symlinks are relative and their resolved targets were audited. The complete SHA manifest is `${RUN_VOLUME}/proof-reducer/stage1-migration-20261206/copy-sha256-manifest.jsonl.gz`, SHA-256 `7a91b7209c44bab6d699ef26764e79ac8179c6f7e26c4836ea64bc43792a62ff`. Copy wall time: 5,814.969 seconds; post-placement audit: 227.714 seconds.

| Cache | Files | Logical bytes |
| --- | ---: | ---: |
| `mathlib-cache-434` | 8,908 | 451,433,503 |
| `mathlib-cache-435` | 9,031 | 455,355,304 |
| `native-helper-cache` | 16 | 1,645,145,728 |

The shared ProofReducer/Extreme container has capacity 699,999,977,472 bytes. External free during copy: 640,118,046,720 → 504,256,368,640 bytes. Internal free during copy: 50,802,008,064 → 48,954,183,680 bytes. After placement audit: external 504,114,073,600; internal 48,782,491,648. After the canary/switch: external 502403653632; internal 48440651776 bytes. These host readings include other writers; allocated-size sums are not a usage cap.

The canary reproduced the two published Nonvanishing aliases from the copied 92-fold result. Build, source inventory, 129 caller contexts, 223 rewritten bindings, fresh kernel replay, axioms and exact target statements passed. All source hashes, audit bytes and 5,848 compiled parts match the internal publication. Differences: 0. Matched transaction wall: 1,429.730 seconds on the drive versus 1,525.322 internally; compiler: 714.619 versus 659.261 seconds. Full canary controller: 26.92 minutes, including preparation, comparison and private-workspace cleanup. Cache state differed; these timings do not isolate storage performance. Peak RSS: 10.102 GiB; minimum driver-recorded internal free: 48204185600 bytes. Live kernel-open paths: 7,536 on drive, 0 legacy run paths.

The finished unpublished canary workspace was erased with records/caches retained: external free 501,427,679,232 → 502,423,900,160 (+996,220,928) bytes. Internal erases: 0. No new savings are counted for this repeated canary.

The external hard floor is 60 GB, internal hard floor 15 GB, with the existing 11 GB shutdown reserves; the RSS hard limit is 36 GiB. Long controllers use caffeinate/nohup. Missing/replaced mounts, disabled ownership, UUID/device changes, drive-failure markers or insufficient space refuse admission/stop the job; there is no internal workspace fallback.

## Internal duplicate erase proposal — not executed

Every row below is inside `${HOME}/stage1-runs.internal-20261206` and has its verified copy at the same relative path under `${RUN_VOLUME}/stage1-runs`. The whole renamed tree is duplicated; it includes the old copies of baselines, published results, caches, receipts and evidence. Keep the active drive copies. Real reclaim is unmeasured because APFS blocks can be shared elsewhere. No row will be erased without the maintainer's explicit erase instruction. Symlink rows mean the link node itself, never its target.

| Relative path in internal backup | Regular files | Logical bytes |
| --- | ---: | ---: |
| `expected-f-1204` | 505,082 | 32,928,536,071 |
| `overnight-1201` | 762,337 | 75,935,947,233 |
| `followup-1202` | 364,488 | 59,173,375,295 |
| `reference-1202` | 533,044 | 122,930,490,084 |
| `generated-g-1204` | 570,775 | 53,753,470,824 |
| `relax-e-1203` | 889,426 | 90,718,374,256 |
| `finish-a-1203` | 1,098,003 | 111,068,175,394 |
| `sweep-1202` | 518,779 | 85,252,278,863 |
| `grh-current` | 0 | 0 |
| `nonvanishing-current` | 0 | 0 |

Machine-readable exact paths: `${RUN_VOLUME}/proof-reducer/stage1-migration-20261206/internal-backup-erase-proposal.json`. Baseline/result per-file SHA entries, cache scope counts, ownership and link receipts are in `verified-copy-audit.json` and `promoted-copy.json` alongside it. The initial documentation-link guard refusal and recovery logs are retained.

The Stage 2 continuation starts from the drive: module-grouped Nonvanishing folds, then remaining wrappers, then GRH subject to the same gates and admissions. Its results are recorded separately from this migration. No merges or paid API calls. Hosted planner checks: 134 passed on `1b6d4c2` (run 47692515978); compiler fixture jobs were skipped in that planner-only refresh.


Continuation close: Nonvanishing publishes 149 additional folds and four wrappers;
GRH publishes its 88-fold pilot. All project gates passed. Final local-job free
space is 483223162880 external and 40225554432 internal bytes; peak project RSS 18.359 GiB.
The two monitor phases recorded 282 + 1 attributed events, zero severe errors. The
internal originals remain intact. Full CI hit its old ten-minute compiler-job
limit after passing the 4.35 kernel suite; final planner 141 passed and the added
native capture control passed locally on both pins. The default full workflow
now has a 30 runner-minute cap but was not rerun. Details and unfinished work are
in [the measured report](STAGE2-MEASURE.md).
