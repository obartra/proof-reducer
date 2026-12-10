# Approved PR F cleanup, 2026-12-04

Host bytes, measured immediately around each erase. Concurrent authorized jobs continued. APFS clone sharing means logical payload bytes differ from host free-space change.

| Attempt | Files erased | Logical bytes | Host free before | Host free after | Host change |
|---|---:|---:|---:|---:|---:|
| nonvanishing-expected-A-recovery2 | 2924 | 11404836952 | 46530453504 | 55155924992 | 8625471488 |
| nonvanishing-expected-A-resume1 | 2924 | 11369475905 | 36691468288 | 46538956800 | 9847488512 |

The erased payload was `A/candidate/.lake/build/ir/**/*.setup.json`; compiled payload had already been removed. The latest explicit workspace authorization covers these failed attempts. All run records, 5,848 build traces, dependency packages and Lake config caches remain. Pre/post record hashes match.

Checked 50 existing result workspaces, 25,921 retained setup files (112,768,577,678 bytes), 2,924 active A3 setup files (11,138,154,755 bytes) and run links: no reference into either erased F workspace.

`nonvanishing-current` resolves to `relax-e-1203/nonvanishing-refined-recovery/A/candidate`; `grh-current` resolves to `reference-1202/grh-final-prune/A/verified-A/candidate`. A3 is kept because live A4 reuses `generated-g-1204/nonvanishing-generated-A3/A/candidate`, as recorded by A4 spec/job/clone and A3 active-retry receipt. This is active work, despite the old A3 attempt being finished.

Standing rule: clean an unpublished finished attempt before the next attempt, preserving records and caches. Baselines, published results, current-linked and actively reused workspaces are protected.

[Exact file manifests, scans, record hashes and erase receipts](archive-manifest.json).
