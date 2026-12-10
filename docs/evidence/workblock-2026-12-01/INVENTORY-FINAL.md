# Final run-directory inventory

Observed 2026-12-02T02:54:42.024741+01:00. Internal free 50,064,953,344 bytes.

Within each row hardlinks are counted once by inode; the older inspection counted path names separately. Allocated sizes repeatedly count shared APFS clone blocks. They are not physical consumption. Nested workblock rows are already included in its top-level size: do not add them a second time. No allocated-size cap applies; the internal free-space floor is 15 GB.

| Run directory | Allocated GB | Files | Status / role |
| --- | ---: | ---: | --- |
| `fixture-refine` | 0.000025 | 7 | Failed fixture refinement; source/evidence retained, failed scratch cleaned |
| `grh-closure-retained` | 21.845631 | 155,827 | Verified closed GRH baseline, APFS clone of accepted one-module cut; source/inventory validated |
| `grh-lean` | 0.053965 | 1,655 | Pinned original readable and compact GRH source repository |
| `grh-m1` | 0.032289 | 842 | Stopped initial compiler-detection failure; duplicates source |
| `grh-m1-bounded` | 0.232002 | 13,406 | Stopped bounded attempt; approved generated build output removed; source/evidence retained |
| `grh-m1-live` | 7.735206 | 149,210 | Stopped RSS failure; approved root build removed, dependency build caches retained |
| `grh-m1-recovered` | 21.832897 | 155,682 | Protected verified unpruned readable GRH baseline |
| `grh-m1-retry` | 0.061198 | 846 | Stopped compiler-detection retry; duplicates source, receipts retained |
| `grh-operational-retained` | 21.833183 | 155,822 | Operational APFS clone of protected GRH; original fingerprint checked |
| `grh-repair-src` | 0.000287 | 21 | Small GRH repair source snapshot |
| `grh-retained-stream` | 0.880361 | 408 | Earlier GRH stream/import equivalence index and evidence |
| `mathlib-cache-434` | 0.469361 | 8,908 | Protected shared downloaded mathlib cache for Lean4.34 |
| `mathlib-cache-435` | 0.473616 | 9,031 | Protected shared downloaded mathlib cache for Lean4.35 |
| `native-helper-cache` | 0.616305 | 6 | Protected compiled native reader/helper cache |
| `nonvanishing-closure-retained` | 23.748116 | 200,908 | Independent kernel-verified 2924-module Nonvanishing closure baseline |
| `nonvanishing-m1` | 0.037286 | 532 | Historical full-run receipts; full work retired only after closure gate; nested evidence held |
| `nonvanishing-retained` | 0.071451 | 30 | Historical verified receipts; superseded by independent closure baseline |
| `nonvanishing-setup` | 0.000029 | 9 | Small setup evidence directory |
| `openai-math` | 2.832949 | 190,061 | Pinned original full OAI source repository |
| `workblock-1201` | 139.449635 | 1,031,416 | Current run outputs, isolated APFS candidates, controller, logs and evidence |

## Workblock contents

| Directory | Allocated GB | Files | Status / role |
| --- | ---: | ---: | --- |
| `__pycache__` | 0.000016 | 1 | Small generated controller bytecode, retained |
| `archive-adoption-fixture-e2tah3or` | 0.000082 | 24 | Local archive transport fixture and evidence |
| `archive-return-roundtrip-_b0ulhc0` | 0.000074 | 24 | Local archive return fixture and evidence |
| `compact-prepared-source` | 0.009183 | 807 | Normalized compact source only; original source unchanged |
| `compact-verified-baseline` | 17.693655 | 156,687 | Stopped incomplete cold build; NOT kernel verified; partial output retained; checkpoint build, complete=False |
| `external-filesystem-check` | 0.000033 | 6 | Read-only external restore target filesystem PASS; no copy/repair/partition change; checkpoint done, complete=True |
| `grh-frontier-profile` | 2.319733 | 18 | Four SQLite-only frontier variants PASS; exact full map; source DB and production unchanged; checkpoint done, complete=True |
| `grh-profile-256` | 18.154099 | 156,063 | Completed control profile; exact full key/owner map; APFS input clone |
| `grh-profile-expanded-reader` | 18.242896 | 155,874 | Completed isolated reader experiment; exact map; original production helper unchanged |
| `grh-trim` | 21.832978 | 155,679 | Accepted one-module cut; unchanged kernel gate PASS; module-result retained; checkpoint done, complete=True |
| `grh-trim-bounded` | 0.950260 | 480 | Ten complete declaration inventories; no safe deletion; accepted closed baseline; checkpoint done, complete=True |
| `nonvanishing-bounded` | 23.784440 | 200,884 | Accepted two-declaration result; fresh kernel PASS; candidate retained; checkpoint done, complete=True |
| `nonvanishing-declarations` | 0.548418 | 297 | Completed reusable stream cone; stopped before candidate edits; verified fallback; checkpoint done, complete=True |
| `nonvanishing-extended` | 11.951436 | 3,571 | 24 inventories; four proposals; no new accepted result; prior two-declaration result retained; checkpoint done, complete=True |
| `nonvanishing-trim` | 23.960642 | 200,887 | Accepted module-closure cut; unchanged fresh kernel gate PASS; checkpoint done, complete=True |

Raw receipt: `${HOME}/stage1-runs/overnight-1201/workblock-1201/inventory-final-1796176482024778000.json`.
Inventory wall time 76.235s; free before/after 50,058,551,296/50,064,953,344 bytes.
