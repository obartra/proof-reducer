# Run inventory at 23:53 CET

All directory paths below are under `${HOME}/stage1-runs/overnight-1201`. Values count shared APFS clone blocks repeatedly and are not measurements of physical space consumed. This read-only scan found 84,027,686,912 allocated bytes in regular files/symlinks and top-level files (78.26 GiB), with 19,919,839,232 volume bytes free. Directory metadata is excluded from this particular scan.

| Directory | Allocated GB | Files | Status and duplicate role |
| --- | ---: | ---: | --- |
| `fixture-refine` | 0.000025 | 7 | Failed fixture refinement; source/evidence retained, failed scratch cleaned |
| `grh-lean` | 0.053965 | 1,655 | Pinned original readable and compact GRH source repository |
| `grh-m1` | 0.032289 | 842 | Stopped initial compiler-detection failure; duplicates source |
| `grh-m1-bounded` | 0.232002 | 13,407 | Stopped bounded attempt; approved generated build output removed; source/evidence retained |
| `grh-m1-live` | 7.735206 | 149,211 | Stopped RSS failure; approved root build removed, dependency build caches retained |
| `grh-m1-recovered` | 21.832897 | 155,683 | Protected verified unpruned readable GRH baseline |
| `grh-m1-retry` | 0.061198 | 846 | Stopped compiler-detection retry; duplicates source, receipts retained |
| `grh-repair-src` | 0.000287 | 21 | Small GRH repair source snapshot |
| `grh-retained-stream` | 0.880361 | 408 | Earlier GRH stream/import equivalence index and evidence |
| `mathlib-cache-434` | 0.469361 | 8,908 | Protected shared downloaded mathlib cache for Lean4.34 |
| `mathlib-cache-435` | 0.473616 | 9,031 | Protected shared downloaded mathlib cache for Lean4.35 |
| `native-helper-cache` | 1.028841 | 10 | Protected compiled native reader/helper cache |
| `nonvanishing-closure-retained` | 23.748116 | 200,918 | Independent kernel-verified 2924-module Nonvanishing closure baseline |
| `nonvanishing-m1` | 0.037286 | 532 | Historical full-run receipts; full work retired only after closure gate; nested evidence held |
| `nonvanishing-retained` | 0.071451 | 32 | Historical verified receipts; superseded by independent closure baseline |
| `nonvanishing-setup` | 0.000029 | 9 | Small setup evidence directory |
| `openai-math` | 2.832949 | 190,061 | Pinned original full OAI source repository |
| `workblock-1201` | 24.519315 | 202,102 | Current run outputs, isolated APFS candidates, controller, logs and evidence |

The two Nonvanishing closure workspaces each report about 23.7 GB including their warm dependency/build state; they share APFS clone extents. The historical full work directory was retired after the kernel gate. The completed cone and run receipts are retained separately. No proof build was running during this scan. Only three existing files changed in its preceding ten-minute window: the transfer log, resource journal and latest status, totaling 231,288 current bytes. The scan itself then created a small inspection receipt.

Full read-only receipt: `${HOME}/stage1-runs/overnight-1201/workblock-1201/internal-growth-inspection-20261201.json`; SHA-256 `d6f9196ec4dda5425dc6871251684d08a92073dd0c2105e6087f5f7848f7003b`.
