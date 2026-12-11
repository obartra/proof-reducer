# Stage 1 follow-up — December 2, 2026

Branch `stage1-trimmer`, PR #6. Both retained project baselines and completed cones were reused; no new project baseline build. $0, no merges, one local heavy job at a time, 36 GiB owned RSS and >15 GB internal free space. Only failed candidate scratch was cleaned; retained inputs, successful outputs, setup state and all evidence remain.

## Results and scopes

Lines use the unchanged nonblank/comment-stripped metric; tokens use the unchanged LeanLean counter. Declarations are compiled `(module, Lean name)` records, including repeated generated copies. The original whole-package Nonvanishing declaration total is unknown because unrelated sources were never built.

### Nonvanishing

| Scope / checkpoint | Files | Lines | Declaration records | LeanLean tokens |
|---|---:|---:|---:|---:|
| Whole package before module cut | 189,309 | 27,659,537 | unknown (unbuilt) | 437,103,926 |
| Target import closure before declaration pruning | 2,924 | 441,096 | 52,554 | 5,842,590 |
| After module pass (whole package = closure) | 2,924 | 441,096 | 52,554 | 5,842,590 |
| Before this follow-up | 2,924 | 441,085 | 52,552 | 5,842,447 |
| Published after follow-up (whole package = closure) | 2,924 | 441,040 | 52,534 | 5,841,852 |

New accepted probe records: **18**. Result: `${HOME}/stage1-runs/followup-1202/nonvanishing-budgeted/bucket-02-generated_family_or_ownership_mismatch/candidate`. Source manifest SHA-256 `5c6e50bb7b2d040efe6b8636d444aa4a6bb890c8631682c8a8340386b6f69125`; source/plan and exact statement checks passed.

Follow-up wall time through publication: 81.70 minutes; peak owned RSS 9.43 GiB; minimum observed free space 49.03 GB. Free space before/after sample: 51.15 / 54.37 GB. Host-wide samples include other work and do not attribute APFS allocation to a candidate.

### Readable GRH

| Scope / checkpoint | Files | Lines | Declaration records | LeanLean tokens |
|---|---:|---:|---:|---:|
| Whole package before module cut | 804 | 299,913 | 64,746 | 4,512,680 |
| Target import closure before declaration pruning | 803 | 299,902 | 64,741 | 4,512,645 |
| After module pass (whole package = closure) | 803 | 299,902 | 64,741 | 4,512,645 |
| Before this follow-up | 803 | 299,902 | 64,741 | 4,512,645 |
| Published after follow-up (whole package = closure) | 803 | 299,846 | 64,737 | 4,511,762 |

New accepted probe records: **4**. Result: `${HOME}/stage1-runs/followup-1202/grh/bucket-02-generated_family_or_ownership_mismatch/candidate`. Source manifest SHA-256 `80d775efd96d7e6bd25735b467bdadb9905149c129dd829ad296047393b09822`; source/plan and exact statement checks passed.

Follow-up wall time through publication: 40.54 minutes; peak owned RSS 13.74 GiB; minimum observed free space 47.33 GB. Free space before/after sample: 50.04 / 49.23 GB. Host-wide samples include other work and do not attribute APFS allocation to a candidate.

## Frozen target cone and retention accounting

The accounting uses the original verified target cone. Dependencies are excluded from closure denominators. Unique names and dependency-wide cone totals are reported separately in the evidence.

| Project | Closure records | Cone records in closure | Root cone unique names | Kept outside cone before follow-up | Kept outside cone after |
|---|---:|---:|---:|---:|---:|
| Nonvanishing | 52,554 | 26,773 | 26,692 | 25,779 (49.05%) | 25,761 |
| Readable GRH | 64,741 | 49,961 | 49,823 | 14,780 (22.83%) | 14,776 |

Primary reasons follow actual planner precedence: shared ownership, availability/agreement of a source inventory, then command-family and syntax checks. Uninspected modules are explicitly labeled by their bounds; their syntax is not guessed. Additional inventories change known classification as well as identifying removals. The whole-module rule preserves imported files, including empty ones, and does not itself protect declaration spans.

The initial and post-probe project directories contain every bucket count and ten examples per bucket (all available if fewer), together with complete compressed declaration records and hashes. The independent validation checks all 40,561 original outside-cone records, bucket totals, examples and compressed-file hashes.

## Primary bucket counts after additional inventories and probes

| Outside frozen cone: disposition / reason | Nonvanishing | Readable GRH |
|---|---:|---:|
| removed | 20 | 4 |
| instance | 9 | 0 |
| decorated_or_attribute_referenced | 0 | 0 |
| syntax_scoped_initialize | 18 | 0 |
| generated_family_or_ownership_mismatch | 1,113 | 1,120 |
| whole_module_import_rule | 0 | 0 |
| other | 24,621 | 13,656 |

Nonvanishing other = 24,610 previous module-limit records, ten ordinary records retained by the bounded plan or restored, and one unrecognized `Lean.Parser.Command.variable` record. GRH other = 13,656 previous source-inventory planning-bound records. Counts in later syntax buckets are lower bounds where an earlier inventory/ownership blocker applies.

## Accepted removals by probe bucket

| Bucket | Nonvanishing | Readable GRH |
|---|---:|---:|
| decorated_or_attribute_referenced | 0 | 0 |
| generated_family_or_ownership_mismatch | 9 | 4 |
| instance | 0 | 0 |
| other | 0 | 0 |
| syntax_scoped_initialize | 9 | 0 |
| whole_module_import_rule | 0 | 0 |

Instances are scheduled last. Each accepted bucket passes the unchanged build, exact compiled inventory, stock kernel replay, independent axiom audit and exact rendered statement comparison. The native audit helper, counter, retained identity checks and existing validity methods are unchanged. Each bucket clones the last verified built workspace; failed later candidates cannot replace it.

## Interruption and limits

Nonvanishing task 48 received SIGTERM and Pueue marked its wrapper Killed at 13:25:27 CET. No configured resource/time guard fired. The child completed a verified fallback with 18 new accepted records; ordinary-declaration recovery was withdrawn and instances were not reached. Sender/intent are not recorded; clarification was requested before any restart. The stale parent monitor and a separate terminal reconciliation receipt are both preserved. A passing intermediate subset is not claimed as a published removal.

An ordinary batch also exposed a strict inventory limit: a recorded copy of `OAI.SevenEighths.HeckeDetectorBatch.Batch.fiber.congr_simp` would move between two modules. The unchanged ownership check rejected that batch before kernel replay. The recorded diff identifies the exact lost/added copy and unchanged canonical owner.

The initial foundational Nonvanishing batch was checkpoint-stopped before acceptance because four commands affected 2,856 local modules. Selection now uses transitive rebuild dependents, a 64-module affected bound, sixteen additional source inventories and four commands per bucket. This is a bounded declaration experiment, not an exhaustive sweep. Shared/orphan/ambiguous generated families remain protected. Probe mode is kernel-tier only and refuses to downgrade a full-tier retained result. Ordinary trim retains full Comparator support; large-project full-tier runs remain outside the approved resource envelope.

## Reader and validation

The compiled reader uses 256-module/384-MiB input bounds and Python batch 256. The measured GRH experiment retained every one of 219,982 keys/owners, reduced launches 98 → 49, and reduced steady cone indexing 416.113 → 269.446 seconds (35.25%), with 1.99 GiB peak child RSS. `reader.py` derives only those two constants from the original audit helper; the reader has its own source hash/cache key and the retained gate helper stays byte-identical.

Local validation: 28 planner/mechanics tests and eight kernel/stream tests on each of Lean 4.35.0 and 4.34.1. The probe fixture was additionally rerun successfully on both pins after the CI resource-policy fix. The first hosted run used seven rounded runner minutes and correctly refused the tiny probe fixture because the disposable Linux runners had about 11 GB free after installing Lean. That fixture now explicitly uses the existing 8 GB test floor; retained-project commands and the local environment keep 15 GB, with a regression test preventing a lower argument from bypassing the configured floor. Linux CI additionally runs full Comparator fixtures. Hosted results and final PR readiness are recorded in [PR #6](https://github.com/obartra/proof-reducer-dev/pull/6) and its checks; this follow-up is capped at 30 rounded runner minutes.

## Reproduce

Use the exact per-project `command.json` and source/toolchain pins under `docs/evidence/followup-2026-12-02/*-probe/`. Raw logs, receipts, failed-trial evidence and accepted workspaces remain under `${HOME}/stage1-runs/followup-1202`. The current aliases identify verified published results. See `stage1/README.md` for read-only accounting, retained probe commands, step budgets and bucket selection. The original closed baselines and frozen cones are required; do not rebuild or erase them.
