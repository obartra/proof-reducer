# Performance profiling

Phase D is in progress. The strengthened dependency-identity gate remains
blocked on Lean 4.34 compatibility after two attempts. Current full-gate trim
profiles and all-three-corpus acceptance comparisons are therefore unavailable;
no historical receipt is upgraded and no performance release is ready.

## Instrumentation and completed analysis runs

`--profile` records CPU and sampled aggregate process-tree memory for each
pipeline phase, including failed phases. The option is checkpoint-bound and
preserved in resume commands. It does not change planning or proof decisions.
Command receipts also include driver and waited-child CPU deltas from POSIX
`getrusage`. Parent and nested child measurements overlap: never add them.
CPU may exceed wall time when workers run concurrently. Instrumentation and
supervision costs are included, without an estimated overhead subtraction.

Memory uses samples every 200 ms plus phase boundaries: aggregate RSS, and on
macOS committed footprint. Brief peaks may be missed. These are observations,
not replacements for the existing requested/hard memory guards. Other platforms
report committed footprint as unavailable. Historical receipts without CPU
observations remain unknown, rather than zero.

One fresh analysis-cache cold/warm pair per corpus completed under the same
instrumented runtime: SardMoreira at Lean 4.36.0 (one target) and zeta23 at
Lean 4.33.0-rc2 (17 targets). Both use retained **already compiled, unpruned**
inputs with authenticated source and compiled-root fingerprints. A dedicated
empty cache namespace starts each corpus's cold cell; its completed cache is
reused by the warm cell. SDKs are shared and excluded; OS page cache is
uncontrolled. These are analysis-cache conditions, not cold project builds.
A report produces candidates only; source build, kernel acceptance and recall
are not established. Each corpus's two serial cells share one original
7,200-second budget and a 100 GB real-volume-growth cap. Idle-aware workers,
30 GiB requested RSS/footprint, 36 GiB hard memory, disk floors and reserves remain.

| Requested bucket | Current coverage |
|---|---|
| Setup/copy | Report startup/publication/supervision residual; its per-bucket memory is unknown. No project copy in these read-only runs. |
| Compiled data and .ilean analysis | Full compiled-plan phase wall/CPU/sampled memory, including its workspace preparation and source mapping. |
| Rewriting/patches | Not executed by `report --fast`. |
| Build: edited/downstream/unchanged | Not executed; current full-gate trim profiling blocked. |
| Kernel replay: load/check split | Not executed; no fabricated split from an outer receipt. |
| Other gates | Not executed; current strengthened gate remains blocked. |

Unexecuted buckets are recorded as null with an explicit reason. A whole-command
memory peak is not assigned to its residual setup bucket. Negative residuals from
incomplete waited-process accounting remain unknown. Evidence will bind exact
reports, profiles, checkpoints, receipts, hashes, conditions and worker policies
after each run completes.

## Completed diagnostic measurements

All four instrumented reports completed. Cold and warm conditions have identical
candidate source-command spans: 69 for SardMoreira and 502 for zeta23. These are
analysis proposals, without current gate acceptance, precision or recall claims.
Source and compiled-root fingerprints stayed unchanged. Values below describe
already compiled inputs, with one observation per cell; no repeatability or
speedup multiple is claimed.

| Corpus / pin | Analysis cache | Whole supervised wall (s) | Analysis wall (s) | Analysis CPU (s) | Analysis RSS / footprint (GB decimal) |
|---|---|---:|---:|---:|---:|
| SardMoreira / v4.36.0 | cold | 456.168 | 454.049 | 358.732 | 8.746 / 2.774 |
| SardMoreira / v4.36.0 | warm | 299.549 | 298.141 | 295.325 | 8.744 / 2.768 |
| zeta23 / v4.33.0-rc2 | cold | 1184.867 | 1179.622 | 1037.667 | 8.579 / 2.925 |
| zeta23 / v4.33.0-rc2 | warm | 968.906 | 964.641 | 919.866 | 8.606 / 2.952 |

Setup/publication/supervision residual wall times were 2.120/1.407 seconds for
Sard cold/warm and 5.245/4.265 seconds for zeta. Their per-bucket memory remains
unknown. All four other requested buckets were unexecuted, as stated above.
[Exact profiles and artifact bindings](evidence/unattended-D1-analysis-profile-results.json).

Within Sard's warm analysis, imported indexing took 70.630s, imported cone
analysis 132.024s, source parsing 75.470s, and direct root-module reads 14.570s.
Within zeta's warm analysis, 42 direct compiled-module batches took 402.179s;
SQLite ingestion took 201.837s and frontier traversal 31.568s. Indexing and the
separate trusted challenge index took 63.191/64.209s; parsing took 59.291s.
These are nested analysis details, not extra buckets to add to the parent total.
The streaming reader already reads compiled parts without importing the full
dependency environment. Imported index/parser paths remain substantial; their
ownership and source exactness must remain intact.

## Experimental analysis transactions

The profile admits a bounded test of SQLite transaction overhead under the D5
analysis work. `report --fast --analysis-batch-commit` changes per-module commits
to one commit after a complete, verified input batch. A truncated batch or budget
exception rolls back the entire current batch, preserving previously committed
batches and the original error. It uses the identical row parser, counts, names,
ownership, imports and dependency edges. It refuses to commit an unrelated caller
transaction. Default ingestion is unchanged. The flag is rejected for trim and
full reports; it is checkpoint/resume-bound and visible in the analysis report.

Five new pure controls pass; the full pure suite has 360 tests, 347 passed and
13 native skips in 2.906s. This is not a native corpus or proof gate result.
Both experimental warm reports completed and passed complete mapping, reference,
root-index and compiled-edge object comparisons, source-plan comparisons and all
ordered SQLite module/declaration rows. Sard compares 655 declaration / 56 module
rows; zeta compares 777,597 / 10,679. Candidate counts alone were insufficient.

| Corpus / pin | Setting | Whole supervised wall (s) | Analysis wall (s) | Analysis CPU (s) | Analysis RSS / footprint (GB decimal) |
|---|---|---:|---:|---:|---:|
| SardMoreira / v4.36.0 | default, D1 warm | 299.549 | 298.141 | 295.325 | 8.744 / 2.768 |
| SardMoreira / v4.36.0 | experimental batch transactions | 388.685 | 387.239 | 275.445 | 8.746 / 2.769 |
| zeta23 / v4.33.0-rc2 | default, D1 warm | 968.906 | 964.641 | 919.866 | 8.606 / 2.952 |
| zeta23 / v4.33.0-rc2 | experimental batch transactions | 1077.046 | 1072.075 | 934.201 | 8.601 / 2.949 |

These observations establish analysis equivalence, with no end-to-end benefit
established. zeta SQLite ingestion observed 146.715s versus 201.837s, while its
direct compiled-part batches observed 442.060s versus 402.179s. Both are nested
within analysis. Whole and analysis wall observations were higher for both
corpora. The experimental cache is cloned from completed D1 cache; the initial
pre-warm D1 seed fingerprint was not saved. This is not a strict matched-seed
speedup experiment. OS page cache is uncontrolled and each cell has one observation.
No multiple, repeatability or proof-gate claim follows. Keep the explicit report-only
flag experimental; default ingestion stays unchanged. No repeat for a favorable time.
[Completed results and exact bindings](evidence/unattended-D5-batch-commit-results.json).

## Optimization admission

D2–D4 remain blocked/deferred: no complete current trim profile or all-three-corpus
gate validation is available. No replay/gate redesign is ranked from a failed
partial gate. Native gate helpers, inventory, axioms, exact statements and private
owner/Prop authority remain unchanged. No kernel-result cache is permitted.
Small internal scratch remains unused; the observed setup residual gives no
reason to activate it. v0.5.0 remains held. The report-only transaction experiment
stays behind its explicit flag, with no default promotion or acceptance claim.
