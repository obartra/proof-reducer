# Stage 1 follow-up — December 2, 2026

Final published measurements are in `../../STAGE1-FOLLOWUP-2026-12-02.md` and
`final-project-results.json`. Nonvanishing accepted 18 new records (nine syntax,
nine generated-family); its queue wrapper was killed during ordinary recovery,
so the verified fallback was retained and instances were not reached. GRH
accepted four records after a fresh stock replay; its protected export hash is
identical to the retained baseline. `*-probe/REPORT.md` contains post-probe
bucket counts and examples. The earlier tables below are the starting state.

Read-only accounting uses the retained verified closure builds and completed
stream cones; no new baseline build was made. Counts below describe the
published outputs at the start of this follow-up. Root-package compiled
declaration records count repeated generated copies in different modules,
matching the existing size/provenance reports. Unique names are also shown.

| Measure | Nonvanishing closure | Readable GRH closure |
|---|---:|---:|
| Closure declaration records before declaration pruning | 52,554 | 64,741 |
| Target cone within closure, declaration records | 26,773 | 49,961 |
| Closure unique names | 52,321 | 64,456 |
| Root-owned target-cone unique names | 26,692 | 49,823 |
| Target cone including dependencies, unique names | 124,195 | 219,982 |
| Outside cone, removed | 2 | 0 |
| Outside cone, kept | 25,779 (49.05%) | 14,780 (22.83%) |

| Exclusive primary retention/removal reason | Nonvanishing | GRH |
|---|---:|---:|
| Removed and gate accepted | 2 | 0 |
| Instance | 0 | 0 |
| Decorated / attribute or export reference | 0 | 0 |
| Syntax / scoped / initialize | 0 | 0 |
| Generated family / compiled ownership mismatch | 530 | 451 |
| Whole-module import rule | 0 | 0 |
| Other: previous inventory/module planning bounds | 25,249 | 14,329 |

These are **actual first blocking reasons**, not an inferred syntax census.
Shared generated ownership and module inventory failure precede command-level
classification. An instance inside an uninspected or ownership-mismatched
module is counted under that earlier blocker. Zero in a syntax bucket does not
mean no such syntax exists. Nonvanishing's 25,249 other records hit the eight
module inspection limit. GRH's 14,329 split into 14,275 planning-budget records
and 54 records in the interrupted last source inventory. The whole-module rule
protects imported files, including empty ones, but permits deleting their
declaration spans, so it accounts for zero retained declaration records here.

Each project directory contains `summary.json`, `REPORT.md` with ten examples
per bucket (or all available if fewer), and the complete hashed
`declarations.json.gz`. Exact source, gate, cone and inventory evidence paths
and hashes appear in the summaries. Dependencies are excluded from the closure
denominators; the dependency-inclusive cone totals must not be compared to
those denominators as if they were all root-package declarations.

Both projects exceed the 1% threshold. The opt-in `stage1 probe` command reuses
their verified gates and built workspaces, inspects up to sixteen additional
modules, and tries up to four commands per bucket with instances last. Its
default 64-affected-module bound avoids rebuilding almost the whole project
for a small exploratory batch. Exact compiled ownership is checked before the
unchanged proof gate. Every accepted bucket has an independent warm candidate;
a later failed candidate cannot overwrite it. Raw run control, receipts and
logs are under `${HOME}/stage1-runs/followup-1202`.

The initial Nonvanishing attempt was checkpoint-stopped before accepting edits
because a target-distance tie through an import hub selected a foundational
module with 2,856 local dependents. Its failed-candidate cleanup receipt records
128,716,800 bytes of observed free-space increase; other host activity limits
allocation attribution. The original verified two-declaration result remained
available. Probe selection now orders by actual transitive rebuild dependents.

The measured reader improvement is enabled only in the compiled stream reader:
256 modules / 384 MiB and Python request batch 256. The original native audit
helper stays byte-identical; baseline/cone identity checks are unchanged. The
derived reader has its own source hash and cache key. The earlier GRH experiment
preserved all 219,982 keys/owners and reduced steady index time from 416.113 to
269.446 seconds (35.25%), with peak child RSS 1.99 GiB. See the prior block's
`GRH-STREAM-PROFILE.md` for the measurement and exact comparison.

Local checks: 28 planner/mechanics tests; eight kernel/stream tests on each of
Lean 4.35.0 and 4.34.1. Linux CI additionally runs full Comparator fixtures;
native macOS cannot reproduce that Bubblewrap tier. Hosted CI usage for this
follow-up is capped at 30 rounded runner minutes.
