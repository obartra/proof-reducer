# Approved interim cleanup — completed

User approved the exact 1,005-file list. All 1,005 erased with a per-file journal; no other file or directory erased. Host free 43,469,213,696→47,287,844,864 B (**+3,818,631,168 B observed**) while the active rebuild continued.12,411 protected file/symlink metadata entries matched;990 distinct retained input setup hashes unchanged. The four retained setup trees were freshly checked again for failed-path references before erasure. The earlier host recovery to 45 GB happened before this erase and is not attributed to it. Original proposal below remains historical.

Audit: `docs/evidence/finish-a-2026-12-03/approved-old-failed-setup-erase`; raw full audit also remains in `${HOME}/stage1-runs/finish-a-1203/approved-old-failed-setup-erase-20261203`. Concurrent host writers mean the volume delta is observational, not exclusive attribution.

# Interim cleanup check — December 3, 2026

User requested a second check while the retry compiles. At the initial scan no additional files were erased. Scanned 22 approved/stopped workspace roots, excluding active output, both baselines, current results, caches, .git, symlinks and records. The earlier payload erasure had already removed the ordinary payload.26 small files (7,369,301 logical bytes) are Setup-named source/build files or lakefile metadata deliberately outside the earlier exact allowlist; preserved. W006/W012 untouched. Both stopped PR D private candidates have zero further ordinary removable payload.

## Historical proposal — subsequently approved and erased

Exactly 1,005 newly generated `.setup.json` files, 3,929,222,853 logical bytes, in three stopped unpublished zero-removal Nonvanishing candidates. Every listed file contains its own failed-candidate prefix, differs by SHA-256 from the retained input setup, and is bound by size/mtime/SHA-256. No published workspace marker or result points to these candidates.

Exact external manifest: `${HOME}/stage1-runs/finish-a-1203/old-failed-generated-setup-erase-proposal.json`. SHA-256 `262c3ee9d6feaad0c83893e00a7560b09f663e974e63c5d856776c09e450baf8`. A compressed exact copy is in this evidence folder.

| Candidate | Files | Logical bytes (not physical saving) |
|---|---:|---:|
|nonvanishing-fallback-prune/A/candidate|971|3,804,306,487|
|nonvanishing-fallback-prune/B/candidate|4|15,809,063|
|nonvanishing-prune/B/candidate|30|109,107,303|

All 8,456 setup files in both verified baselines and both current results were content-checked: no reference to any proposed failed root. Their path/content digests are bound in the manifest. Unchanged setup files, all caches, source/metadata, logs, receipts, evidence and provenance remain excluded.

The user’s earlier “keep every setup” instruction required a separate explicit exception for this exact list. That exception was received, protection was rechecked, and the measured result is recorded above. Logical sizes were not treated as physical savings.
