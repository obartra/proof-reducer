# Disk emergency inventory — 2026-12-01

**Current rule:** no allocated-size cap. Keep internal volume free space above 15 GB. The allocated-size cap below is a historical snapshot, superseded by the maintainer's later instruction. Retained setup JSON files are preserved. The approved failed GRH root build erase is separately recorded in `grh-live-cleanup.json`.

All paths below are under `${HOME}/stage1-runs/overnight-1201`. The complete tree was moved out of Documents by a same-volume rename; every entry was verified by inode and metadata fingerprint. No second workspace copy was created. Allocated directory sizes count shared APFS clone extents in each directory; physical space recovered is reported separately.

| Directory | GB (decimal) | What it is |
| --- | ---: | --- |
| `fixture-refine` | 0.000025 | failed fixture refinement; evidence retained; failed candidate now cleaned |
| `grh-lean` | 0.053965 | pinned original GRH source repository |
| `grh-m1` | 0.032289 | stopped initial attempt; compiler detection failed |
| `grh-m1-bounded` | 0.232002 | stopped bounded attempt; generated build output removed; source/evidence retained |
| `grh-m1-live` | 7.831159 | stopped attempt; exceeded RSS; duplicates GRH source/dependency build |
| `grh-m1-recovered` | 21.832897 | retained verified GRH kernel baseline, unpruned |
| `grh-m1-retry` | 0.061198 | stopped compiler-detection retry; source/evidence retained |
| `grh-repair-src` | 0.000287 | small GRH repair source snapshot |
| `grh-retained-stream` | 0.880361 | earlier stream/import equivalence index and evidence |
| `mathlib-cache-434` | 0.469361 | shared downloaded 4.34 mathlib cache; protected |
| `mathlib-cache-435` | 0.473616 | shared downloaded 4.35 mathlib cache; protected |
| `native-helper-cache` | 0.514421 | compiled native reader/helper cache; protected |
| `nonvanishing-m1` | 25.998234 | actual retained Nonvanishing workspace, despite failed original checkpoint |
| `nonvanishing-retained` | 0.071447 | completed verified Nonvanishing receipts; work links to nonvanishing-m1/work |
| `nonvanishing-setup` | 0.000029 | small setup evidence directory |
| `openai-math` | 2.832949 | pinned original full OAI repository |
| `workblock-1201` | 0.000041 | current resource supervisor and workblock evidence |

Total: 61,302,771,712 allocated bytes. Cap: 40,000,000,000 bytes. Free volume space: 36,634,632,192 bytes. Builds are paused above the cap.

Cleanup already performed: 17,065,267,200 allocated bytes of approved grh-m1-bounded build trees; negligible measurable physical recovery because of shared blocks. Emergency follow-up removed its 1,503,232-byte generated Lake configuration and 110,592-byte failed fixture candidate (122,880-byte observed volume increase). Nonvanishing build remains protected: retained/work is the same tree as nonvanishing-m1/work.

A complete per-entry relocation fingerprint and exact cleanup paths are in the adjacent JSON evidence files. Historical receipts are immutable and may refer to the former Documents prefix; replace that prefix with `${HOME}/stage1-runs/overnight-1201` when resolving them.
