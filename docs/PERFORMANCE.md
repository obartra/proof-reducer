# Performance profiling

These timings measure analysis, building and verification on the specified target sets.

**Selection profile · `extract`.** Historical proof-reducer measurements here predate the profile flag. They cover target-directed extraction without a numbered-family filter. The original checks and limitations still apply.

Batteries (`List.headD_eq_head?`) figures are **for this theorem only**. SardMoreira (`dimH_image_le_sardMoreiraBound_of_finrank_le`) figures are **for this theorem only**. The zeta23 figures cover the 17 Solution targets in `comparator.json`. They exclude the separate ξ′ and bandwidth-one results.

In [v0.4.1](releases/v0.4.1.md), `report --fast` uses the root collector by default. Use `--no-root-analysis` for the previous collector. The warm trim measurements below include the fresh kernel checks.

The v0.4.0 validation passes all three corpora with unchanged accepted source spans: Batteries 46, Sard 69 including emitted patches, Zeta 502. The root collector was opt-in in v0.4.0. Sard's sixty-second goal is observed only warm; Zeta's five-minute goal is observed cold and warm. The parser still imports syntax dependencies. Shared replay diagnostics were dropped/shelved after the maintainer's bounded investigation; no replay-speed or default-promotion claim follows. [v0.4.0 scope](releases/v0.4.0.md).

The Phase D sections below preserve historical failures and measurements. The old Lean 4.34 compatibility block was resolved before v0.3 releases; it is not a current release block. These historical report runs executed no proof gate. Current root-collector and fresh certification evidence follows later in this document.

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


## Root-only compiled analysis: preparation and corrected protocol

The initial batched collector failed on shared theorem realizations stored in root and dependency modules. The corrected collector uses one bounded process and exact compiled type/owner information, traversing dependency proof bodies transiently to construct exact target reachability. Only root declaration/reference records and minimal dependency metadata are serialized. No dependency environment is imported by this collector.

A compiled source-parser attempt then failed on actual corpora because an imported external declaration lacked interpreter support. The final prototype restores the unchanged interpreted `ReferenceSyntax.lean` path with authentic imported and scoped syntax. The parser still imports dependencies; it is the remaining source of the large report memory peak. No textual grammar shortcut or source-command elaborator is used.

Both infrastructure failures, native controls and original corpus clocks/storage origins remain recorded. Successful ordinary cold/warm reference cells were reused by verified hashes rather than repeated. Five-pin native and all-three-corpus complete-object/candidate-span equality checks now pass. The flag remains opt-in for `report --fast`, rejecting trim, full reports and SQLite batching. Defaults and proof gates remain unchanged.

## Root compiled-data report observations, 15 December 2026

The report-only prototype preserves complete mapping, reference, index and root-edge objects, plus every compared candidate-plan field and source span: 69 SardMoreira candidates and 502 zeta23 candidates. These are unverified reports, not new removal acceptance. Five-pin native equivalence controls pass.

| Corpus | Ordinary cold / warm (s) | Root collector cold / warm (s) | Root cold / warm peak RSS (GB) | Root cold / warm committed footprint (GB) |
| --- | ---: | ---: | ---: | ---: |
| Batteries control, Lean 4.35 | 18.291 / 7.167 | 7.474 / 3.456 | 1.852 / 1.882 | 0.679 / 0.707 |
| SardMoreira, Lean 4.36 | 220.313 / 146.253 | 145.835 / 51.419 | 7.914 / 8.576 | 2.774 / 2.775 |
| zeta23, Lean 4.33 RC2 | 487.418 / 325.325 | 158.348 / 57.389 | 8.739 / 8.756 | 3.060 / 3.066 |

These are whole supervised report commands, decimal GB. The under-60-second Sard goal is met only warm; its cold report misses. The under-five-minute zeta goal is observed cold and warm. There is one observation per cell, no repeatability or speedup-multiple claim. Analysis caches start empty for cold cells; warm cells reuse their own cold cache. Inputs were already compiled and unpruned. SDKs are shared/excluded and OS page cache is uncontrolled. Successful ordinary cells were retained by artifact hashes after two infrastructure corrections; original two-hour corpus clocks and storage origins/highwaters include the failures and downtime. Cold includes helper compilation.

The collector reads compiled data in one process, retains only root index/reference records and minimal dependency metadata, and traverses dependency proof bodies transiently to certify exact reachability and shared theorem ownership. It does not import an environment. The authentic interpreted source parser still imports dependencies for syntax, and dominates remaining warm time and memory. These measurements predate the v0.4.1 fast report default. Per-command wall and peak observations, overlapping nested analysis measurements, cache limitations and hashes are in [the evidence](evidence/unattended-takeover-root-analysis-results.json). Do not add nested walls or peaks.

The Batteries control independently matches all compared analysis objects and source-plan fields at 46 candidates; its fresh final gate also accepts the same 46 source commands. Its report-only observations use the same one-observation/cache and OS limitations as the table. The [Batteries evidence](evidence/unattended-takeover-Batteries-root-analysis-results.json) supplements the preserved Sard/Zeta observations. Fresh full Sard certification (including emitted patches) and Zeta certification also pass with unchanged 69/502 accepted source spans. Report equality remains separate from those gates. [Sard gate](evidence/unattended-takeover-Sard-phase3-certification.json), [Zeta gate](evidence/unattended-takeover-Zeta-phase3-certification.json).

## Warm trim with integrated identity checks

Identity verification loads the external import state once per compiled context, then derives separate views for extension metadata and stock root replay. The replay seed excludes all root modules. Partial and unsafe declarations skipped by stock replay still require compiled-input identity. The original fingerprint map lasts one run and is keyed by compiled content. Every gate performs fresh kernel checks.

| Corpus | Earlier trim (s) | Integrated trims (s) | Earlier identity commands (s) | Integrated identity commands (s) |
|---|---:|---:|---:|---:|
| Batteries | — | 25.9, 27.1 | — | 5.3, 5.5 |
| SardMoreira, including applied patches | 1,289.9 | 960.5, 966.0 | 471.9 | 263.0, 260.9 |
| zeta23 | 3,857.3 | 3,594.5, 3,550.6 | 508.8 | 257.8, 245.3 |

Each earlier time is one observation. Each integrated time is a separate warm run with one worker, compiled inputs, compiler caches, an identical verified baseline and a fresh output. The OS page cache was uncontrolled. Total times include Python hashing and validation between commands. Identity command times exclude that work. Build and replay times also varied. These observations do not establish a general speedup factor.

Before timing, the ordinary and integrated audits agreed on all three corpora, including both applied SardMoreira patches. Both timed rounds reproduced the accepted edits and savings. Use `PROOF_REDUCER_IDENTITY=ordinary` to run the independent import path or `PROOF_REDUCER_IDENTITY=shadow` to require both paths to agree.

Peak memory in the zeta23 warm profile was 25.71 GiB supervised RSS, set by the main Lake build (25.61 GiB). Definition identity peaked at 15.27 GiB and stock kernel replay at 6.23 GiB. Each is one observation.

The historical 809.0-second SardMoreira run predates the additional identity audit. Its two patches were checked. The later 1,289.9-second baseline includes 471.9 seconds of identity commands, accounting for most of the difference. The two policies were measured separately.
