# Stage 1 run consolidation — final step

Pruning steps 1–4 were reported before this inventory. Baselines and latest results stay at their existing paths. Every receipt, log, provenance/evidence file and shared Mathlib/helper cache is retained. No allocated-size cap or folder-size savings estimate is used.

## Approved payload erasure — 2026-12-03

Completed the user's approval for W001, W002, W003, W004, W008, W009, W010, W014, W017, W018, W019, W020, W022, W023, W024, W025, W026, W027, W028, W029. Erased **119,209 source/root build files** across 11 rows; the other 9 already had no eligible payload. All 20 rows now have zero eligible payload files. **W006 and W012 remain untouched.** All other unapproved workspaces, both verified baselines, the latest results and GRH's private backing workspace remain untouched.

| Host free space | Bytes | Decimal GB |
|---|---:|---:|
| Immediately before erasure | 34,120,806,400 | 34.121 |
| After erasure and protected-file verification | 34,587,770,880 | 34.588 |
| Observed change | +466,964,480 | +0.467 |

These are real host available-space observations, not allocated folder sizes. Other jobs remained active, so the change is not exclusively attributable to this erase. Every per-row observation remained above 15 GB.

Preserved every setup/cache/log/receipt/provenance/evidence child, including all `*.setup.json`, all `.lake/packages`, shared/helper caches, `.git`, symlinks and Lake `.trace` logs. Non-code metadata, documentation and source patches were conservatively retained as provenance. No retained baseline was rebuilt. A metadata snapshot (path, device/inode, mode, size, modification time and link target) of 2,559,883 protected/kept entries matched before and after; these are metadata comparisons, not content hashes. Empty unprotected payload directories were removed only after their approved files were erased.

Audit directory: `${HOME}/stage1-runs/reference-1202/approved-payload-20261203`. `plan.json.gz` records the exact allowlist before erasure; `erased-files.jsonl.gz` records every erased file; `protected-before.jsonl.gz` / `protected-after.jsonl.gz` record the protected snapshots; `execution.json` records host free space before/after each row. `proposal-before.md` preserves the original approval table.

## Workspace payload inventory and approval list

Every proposed row is **payload only**: source/root build output; exclude all `.setup.json`, `.lake/packages`, shared/helper caches, logs, receipts, provenance and evidence. Setup state requires a separate explicit exception. The approved rows below were erased as recorded above; protected residues stay in place. Other rows remain retained.

| Path | What it is | What supersedes it | Disposition |
|---|---|---|---|
| W001 `${HOME}/stage1-runs/followup-1202/grh/bucket-02-generated_family_or_ownership_mismatch/candidate` | superseded verified result (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W002 `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-01-syntax_scoped_initialize/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W003 `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-02-generated_family_or_ownership_mismatch/candidate` | superseded verified result (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W004 `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-04-other/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W005 `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work` | verified baseline/latest published workspace (gate=True, complete=True) | keep | keep |
| W006 `${HOME}/stage1-runs/overnight-1201/grh-lean/grh` | old attempt/input workspace (gate=None, complete=None) | ${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate | keep — explicit user instruction; untouched |
| W007 `${HOME}/stage1-runs/overnight-1201/grh-lean/grh-compact` | old attempt/input workspace (gate=None, complete=None) | distinct compact variant; no replacement asserted | keep |
| W008 `${HOME}/stage1-runs/overnight-1201/grh-m1/work` | old attempt/input workspace (gate=None, complete=False) | ${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W009 `${HOME}/stage1-runs/overnight-1201/grh-m1-bounded/work` | old attempt/input workspace (gate=None, complete=False) | ${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W010 `${HOME}/stage1-runs/overnight-1201/grh-m1-retry/work` | old attempt/input workspace (gate=None, complete=False) | ${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W011 `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work` | verified baseline/latest published workspace (gate=True, complete=True) | keep | keep |
| W012 `${HOME}/stage1-runs/overnight-1201/openai-math/lean` | old attempt/input workspace (gate=None, complete=None) | keep | keep — explicit user instruction; untouched |
| W013 `${HOME}/stage1-runs/overnight-1201/workblock-1201/compact-prepared-source` | old attempt/input workspace (gate=None, complete=None) | distinct compact variant; no replacement asserted | keep |
| W014 `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-bounded/candidate` | superseded verified result (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W015 `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/candidate` | private build path backing the kept verified checkpoint | required by kept GRH checkpoint setup state | keep: recorded checkpoint backing path, dependency check pending |
| W016 `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate` | verified baseline/latest published workspace (gate=True, complete=True) | keep | keep |
| W017 `${HOME}/stage1-runs/reference-1202/grh-prune/A/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W018 `${HOME}/stage1-runs/reference-1202/grh-resumed-prune/B/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W019 `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/A/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W020 `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/B/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W021 `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate` | verified baseline/latest published workspace (gate=True, complete=True) | keep | keep |
| W022 `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/A/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W023 `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/B/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W024 `${HOME}/stage1-runs/reference-1202/nonvanishing-v9-refusal-prune/A/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W025 `${HOME}/stage1-runs/sweep-1202/grh-sweep/ordinary/candidate` | superseded verified result (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W026 `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-sweep/ordinary/candidate` | superseded verified result (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W027 `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-sweep/instances/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W028 `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary/candidate` | superseded verified result (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |
| W029 `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/ordinary/candidate` | failed candidate or protected scratch residue (gate=True, complete=True) | ${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate | approved payload erased; all setup/cache/log/receipt/provenance/evidence children retained |

## Other run containers, caches and record directories

All listed below are retained; loose files in these containers are control, logs or evidence and are not erased. The JSON inventory enumerates every discovered workspace, link and record/cache directory (source trees stop at the workspace boundary).

- `${HOME}/stage1-runs/followup-1202` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/followup-1202/grh` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/followup-1202/grh/bucket-02-generated_family_or_ownership_mismatch` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/followup-1202/grh/bucket-02-generated_family_or_ownership_mismatch/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/followup-1202/grh/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/followup-1202/grh/result` — link; retain link/receipt → `${HOME}/stage1-runs/followup-1202/grh/bucket-02-generated_family_or_ownership_mismatch/candidate`
- `${HOME}/stage1-runs/followup-1202/grh/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work`
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-01-syntax_scoped_initialize` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-01-syntax_scoped_initialize/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-02-generated_family_or_ownership_mismatch` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-02-generated_family_or_ownership_mismatch/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-04-other` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-04-other/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/result` — link; retain link/receipt → `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-02-generated_family_or_ownership_mismatch/candidate`
- `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/grh-current` — link; retain link/receipt → `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate`
- `${HOME}/stage1-runs/nonvanishing-current` — link; retain link/receipt → `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate`
- `${HOME}/stage1-runs/overnight-1201` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/fixture-refine` — prior fixture/roundtrip records and payload; propose non-record payload only, retain evidence
- `${HOME}/stage1-runs/overnight-1201/fixture-refine/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/grh-closure-retained` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/result` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work`
- `${HOME}/stage1-runs/overnight-1201/grh-lean` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/grh-m1` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/grh-m1/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/grh-m1-bounded` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/grh-m1-bounded/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/grh-m1-retry` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/grh-m1-retry/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/grh-repair-src` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/grh-repair-src/stage1` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/grh-repair-src/stage1/__pycache__` — cache; keep
- `${HOME}/stage1-runs/overnight-1201/grh-retained-stream` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/mathlib-cache-434` — cache; keep
- `${HOME}/stage1-runs/overnight-1201/mathlib-cache-435` — cache; keep
- `${HOME}/stage1-runs/overnight-1201/native-helper-cache` — cache; keep
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/result` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-m1` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-m1/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-retained` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-retained/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-retained/result` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-m1/work`
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-retained/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-m1/work`
- `${HOME}/stage1-runs/overnight-1201/nonvanishing-setup` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/openai-math` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/__pycache__` — cache; keep
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-adoption-fixture-e2tah3or` — prior fixture/roundtrip records and payload; propose non-record payload only, retain evidence
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-adoption-fixture-e2tah3or/control` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-adoption-fixture-e2tah3or/old-control` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-adoption-fixture-e2tah3or/partial` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-adoption-fixture-e2tah3or/partial/link` — link; retain link/receipt → `/nonexistent-absolute-target`
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-adoption-fixture-e2tah3or/payload` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-adoption-fixture-e2tah3or/payload/link` — link; retain link/receipt → `/nonexistent-absolute-target`
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-adoption-fixture-e2tah3or/review` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-return-roundtrip-_b0ulhc0` — prior fixture/roundtrip records and payload; propose non-record payload only, retain evidence
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-return-roundtrip-_b0ulhc0/destination` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-return-roundtrip-_b0ulhc0/destination/link` — link; retain link/receipt → `/nonexistent-absolute-target`
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-return-roundtrip-_b0ulhc0/destination/sub` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-return-roundtrip-_b0ulhc0/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/archive-return-roundtrip-_b0ulhc0/review` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/external-filesystem-check` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/external-filesystem-check/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/grh-frontier-profile` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/grh-frontier-profile/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/grh-trim-bounded` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/grh-trim-bounded/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/grh-trim-bounded/result` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work`
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/grh-trim-bounded/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work`
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-bounded` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-bounded/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-bounded/result` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-bounded/candidate`
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-bounded/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-declarations` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-declarations/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-declarations/result` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/overnight-1201/workblock-1201/nonvanishing-declarations/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/reference-1202` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/reference-1202/grh-final-prune` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/A` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/B` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/B/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/result` — link; retain link/receipt → `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate`
- `${HOME}/stage1-runs/reference-1202/grh-final-prune/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work`
- `${HOME}/stage1-runs/reference-1202/grh-final-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-prune` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-prune/A` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-prune/A/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-prune/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-prune/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/grh-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/reference-1202/grh-prune/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work`
- `${HOME}/stage1-runs/reference-1202/grh-reference-roles-v1` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-roles-v1/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-reference-v1` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-v1/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-reference-v2` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-v2/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-reference-v3` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-v3/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-reference-v4` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-v4/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-reference-v5` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-v5/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-reference-v6` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-v6/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-reference-v7` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-v7/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-reference-v8` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/grh-reference-v8/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-resumed-prune` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-resumed-prune/A` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-resumed-prune/A/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-resumed-prune/B` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/grh-resumed-prune/B/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-resumed-prune/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-resumed-prune/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/grh-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/reference-1202/grh-resumed-prune/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work`
- `${HOME}/stage1-runs/reference-1202/grh-resumed-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/grh-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-classification-final-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/A` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/A/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/B` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/B/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-prune/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/reference-1202/nonvanishing-fallback-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/result` — link; retain link/receipt → `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/A/candidate`
- `${HOME}/stage1-runs/reference-1202/nonvanishing-final-prune/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/reference-1202/nonvanishing-final-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-prune` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/A` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/A/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/B` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/B/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/reference-1202/nonvanishing-prune/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-roles-v1` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-roles-v1/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v1` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v1/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v2` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v2/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v6` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v6/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v7` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v7/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v8` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v8/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v9` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/reference-1202/nonvanishing-reference-v9/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-v9-refusal-prune` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-v9-refusal-prune/A` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/reference-1202/nonvanishing-v9-refusal-prune/A/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-v9-refusal-prune/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/reference-1202/nonvanishing-v9-refusal-prune/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/reference-1202/nonvanishing-v9-refusal-prune/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/reference-1202/nonvanishing-v9-refusal-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/sweep-1202/__pycache__` — cache; keep
- `${HOME}/stage1-runs/sweep-1202/before-instance-only-option` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/sweep-1202/ci-snapshots` — control/source/evidence container; retain records
- `${HOME}/stage1-runs/sweep-1202/grh-classification` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v2` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v2/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v3` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v3/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v4` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v4/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v5` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v5/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v6` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v6/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v7` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v7/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v8` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v8/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v9` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/grh-classification-v9/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-sweep` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/grh-sweep/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-sweep/instances` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/grh-sweep/instances/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-sweep/ordinary` — grh attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/grh-sweep/ordinary/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/grh-sweep/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/grh-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/sweep-1202/grh-sweep/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/grh-closure-retained/work`
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-sweep` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-sweep/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-sweep/ordinary` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-sweep/ordinary/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-sweep/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-checkpoint-sweep/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v10` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v10/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v11` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v11/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v12` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v12/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v4` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v4/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v5` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v5/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v6` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v6/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v9` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-classification-v9/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instance-classification-v13` — classification/source-reference evidence; superseded versions retained as provenance
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instance-classification-v13/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-sweep` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-sweep/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-sweep/instances` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-sweep/instances/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-sweep/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-instances-sweep/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/instances` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/instances/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/result` — link; retain link/receipt → `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/ordinary/candidate`
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-resumed-sweep/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-source-snapshot` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/instances` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/instances/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/ordinary` — nonvanishing attempt/profile container; successor is retained baseline/current result; records retained
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/ordinary/evidence` — evidence/provenance; keep
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/result` — link; retain link/receipt → `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-02-generated_family_or_ownership_mismatch/candidate`
- `${HOME}/stage1-runs/sweep-1202/nonvanishing-sweep/work` — link; retain link/receipt → `${HOME}/stage1-runs/overnight-1201/nonvanishing-closure-retained/work`
- `${HOME}/stage1-runs/sweep-1202/pueue-source` — control/source/evidence container; retain records

## Earlier erasure (before the payload approval)

Erased only 2397 listed root-package compiled files under `${HOME}/stage1-runs/reference-1202/grh-prune/A/candidate/.lake/build`. The known failed run accepted zero new commands; no published result points to it. Preserved 4023 other files, including every setup file, with inode/size/mtime checks. Actual host free: **32,053,080,064 → 34,345,594,880 bytes**, observed change **+2,292,514,816 bytes**. Other jobs remained active, so the delta is an observation, not exclusive attribution. The exact per-file list and before/after receipt are in `docs/evidence/reference-2026-12-03/consolidation`. At that time no other manual erase had occurred; the subsequent approved payload erasure is recorded above.

Additional approval option: root build `*.setup.json` left in failed, unreferenced attempts is preserved under the standing no-touch rule. Removing that state requires an explicit exception; its physical gain is unmeasured. Baseline/latest setup state is excluded.

Consolidation start free: 32,053,510,144 B. After the single manual erase: 34,345,594,880 B. The per-item erase measurement is 32,053,080,064 → 34,345,594,880 B. This was the observation before the subsequent payload approval recorded above. The root resolves to `${HOME}/stage1-runs`, outside Documents/CloudStorage. No workspace relocation was performed.

The kept GRH checkpoint records its private source/build path `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/candidate`. That backing workspace is retained conservatively pending a complete setup-path dependency check; the one sampled setup path did not establish such a reference. Proposed source/build payload removals also exclude `.git` provenance.
