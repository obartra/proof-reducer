# Results and reproduction

See also the [14-target MarkoffModP extract](MARKOFFMODP.md) with verified patches and the [four-target AxiomMath extract](AXIOMMATH.md) with separate fresh replays.

These measurements show how much source each run removed while keeping its selected results.

**Selection profile · `extract`.** Historical proof-reducer measurements here predate the profile flag. They cover target-directed extraction without a numbered-family filter. The original checks and limitations still apply.

Batteries (`List.headD_eq_head?`) figures are **for this theorem only**. SardMoreira (`dimH_image_le_sardMoreiraBound_of_finrank_le`) figures are **for this theorem only**. The zeta23 figures cover the 17 Solution targets in `comparator.json`. They exclude the separate ξ′ and bandwidth-one results.

IDs identify a corpus, target set and measured step; they are not a ranking of whole projects. Files, nonblank non-comment lines and LeanLean tokens count root-package source only. A command may generate multiple compiled records. Dependencies and the emitted import-only wrapper are excluded from source savings. Kernel and archive rebuilt-kernel assurance must not be conflated.

| ID | Corpus / step | Files | Lines | Tokens | Tier |
|---|---|---:|---:|---:|---|
| R001 | Nonvanishing package → import closure | 189,309 → 2,924 | 27,659,537 → 441,096 | 437,103,926 → 5,842,590 | kernel |
| R001 | Nonvanishing closure declarations | 2,924 → 2,924 | 441,096 → 338,757 | 5,842,590 → 4,268,818 | kernel |
| R002 | Readable GRH closure declarations | 803 → 803 | 299,902 → 298,537 | 4,512,645 → 4,492,258 | kernel |
| R003 | zeta23 package → import closure | 323 → 190 | 80,911 → 48,950 | 1,151,257 → 677,650 | kernel |
| R003 | zeta23 closure declarations | 190 → 190 | 48,950 → 43,809 | 677,650 → 605,192 | kernel |
| R004 | DeepMind package → import closure | 7,479 → 67 | 4,809,582 → 17,705 | 63,035,047 → 205,365 | kernel |
| R004 | DeepMind closure declarations | 67 → 67 | 17,705 → 17,705 | 205,365 → 205,365 | kernel |
| R005 | Batteries package → import closure | 270 → 1 | 20,548 → 495 | 229,700 → 7,719 | kernel |
| R005 | Batteries closure declarations | 1 → 1 | 495 → 453 | 7,719 → 7,010 | kernel |
| R006 | RH archive outside source-constant cone | 17,777 modules | 1,271,622 outside-cone lines | 19,809,807 / 237,123,043 (8.35%) | measurement only; upper bound |
| R007 | RH archive A005 root-package component | −71 | −4,534 | −74,838 | rebuilt-kernel; not kernel |
| R008 | Nonvanishing closure Stage 2, after R001 | 2,924 → 2,924 | 338,757 → 338,452 | 4,268,818 → 4,251,027 | kernel |
| R009 | GRH closure Stage 2, after R002 | 803 → 803 | 298,537 → 298,503 | 4,492,258 → 4,485,418 | kernel |
| R010 | SardMoreira whole-package patches | 23 → 23 | 3,823 → 3,247 | 43,385 → 36,148 | kernel; 68 commands, 2 patches |
| R010 | SardMoreira closure within the same patches | 19 → 19 | 3,513 → 3,128 | 40,239 → 35,374 | kernel; same 68 commands, 2 patches |
| R011 | Community RH baseline | unavailable | unavailable | unavailable | failed baseline; no patches |

Current outreach IDs are R010 (SardMoreira) and R011 (community riemann-hypothesis). R011 is a failed baseline, with no removable count or patch gate; its failure bundle is deliberately not a verified-result claim. R010 accepted all 68 diagnostic source names (44 from the historical 211-name list), with 50 rebuilds, 46 sweep withdrawal entries and seven ultimately retained sweep proposals. It took 5,634.422 seconds and 9,508,634,624 bytes peak RSS. Original-package patch-mode counts preserve all modules; they are not module-extraction savings.

The experimental Stage 2 rows comprise 241 folds and six wrappers for Nonvanishing and 88 folds for GRH. They are cumulative outcomes of the research controllers, not passes in the public `trim` command. Counts are not added again to the Stage 1 rows.

## Pins and targets

| ID | Source pin | Lean | Mathlib |
|---|---|---|---|
| R001 / R008 | openai/math `3344da59991ed94f9ba711217b29c1d760badfa6` | 4.34.1 | `d13f23b723b8a846827a245b89c10fc7d3f11612` |
| R002 / R009 | lsernau/grh-lean (readable GRH) `72fead102f663d5c7a407964a13dc0cf9d977207` | 4.35.0 | `56a005855ea17e0b0958f73ec801ae140b0a1679` |
| R003 | anthropics/formal-math `6bb031d7ecd6f25331359cd20e5d4333f389da9b`, subdir zeta23 | 4.33.0-rc2 | `51e6992efd06126df61a496bebf8f49482a4e129` |
| R004 | google-deepmind/code-verification `72cffaefbd014bdc9dea1765251eb851cf02914a` | 4.35.0 | `56a005855ea17e0b0958f73ec801ae140b0a1679` |
| R005 | leanprover-community/batteries `66e469188fe07963e5cf666c7d4433f45b8131c5` | 4.35.0 | none |
| R006 / R007 | certified RH archive, source-copy manifest SHA-256 `71bf6db80db6d9493bda005871ecb3036369a17b699e0c574aa6676fbf82f00a` | 4.33.1 | `0df444a360eaa60ab8c11dca51a86af692955474` |

R010 pins urkud/SardMoreira `2786449df1be8e744079aec91b2fdc7e9715264b`, Lean 4.36.0, Mathlib `883bd4ca0e5833c055051316e60e5ee67590ea61`, targeting `dimH_image_le_sardMoreiraBound_of_finrank_le`. R011 pins leanprover-community/riemann-hypothesis `ad8a6291bfa0daef125ed7b088adfa11a0722a19`, Lean 4.37.0-rc1, Mathlib `31ce06eaadf4a200c0e1407c5f10953cf606b8f8`, with its five main targets recorded in the failure spec.

R001 targets `OAI.riemannZeta_ne_zero_of_seven_eighths_lt_re`. R002 and the archive use the five main RH targets recorded in their specs. R003 uses all 17 headline Solution targets, enumerated in its spec rather than a single convenient wrapper. R004 targets `Proven.ForwardSecrecy.forward_secrecy`; R005 targets `List.headD_eq_head?`. The archive is identified by source tree `24df20b62d9976ccd20da819bc20b16f808f0fdd`, original tarball SHA-256 `9631b4f020199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc`, and the certified copy manifest, not an invented upstream Git commit. [Pinned archive/cache instructions](https://github.com/homeowmorphism/riemann-hypothesis-original/blob/545e2b54604508ae6845a05d431a9c966cfe7276/verification/CACHE.md) identify its distribution; these measurements reused the retained archive. R008–R009 inherit their Stage 1 pins.

The historical [Stage 1 table](history/STAGE1-RESULTS.md) separates each rule's contribution and records exact retained-input specs. [Stage 2 history](history/STAGE2-MEASURE.md) records pilot retries, restores and cost limits. [Final DeepMind release report](history/V01-RELEASE-FINAL-2026-12-13.md) supersedes the earlier failed emission outcome; it did not add a declaration saving. No historical failure is erased by the final success.

## Weak and failed results

New AI-generated validation did not reproduce a general 20% saving in closure tokens: zeta23 10.69%, DeepMind 0%, human control 9.19%. The two-input [tool comparison](COMPARISON.md) includes leaner deletion build failures and the file-local scope of `#show_unused`. Current-main SardMoreira and riemann-hypothesis reports retain static candidates, time-admission failures and incomplete gates separately.

R006's old 13.53% projection was superseded by an 8.35% source-constant upper bound. Namespace-only dependencies still defeated a later build canary, so even that bound is not elaboration-safe. R007's 71-module removal includes the earlier A002 five-module result; do not add them. Every one of its 93 rebuilt modules passed stock replay, and axiom/statement gates passed. Full unchanged baseline replay is paused at 8,171/146,440, so R007 remains rebuilt-kernel. Larger rejected B plans have zero published savings.

## Evidence bundles

The [registry](evidence/results/registry.json) contains each permanent ID, tier, asset name and SHA-256. Per-ID spec and manifest files under `docs/evidence/results/` bind original and sanitized bytes. Download `R001-evidence.tar.gz`, and similarly for each ID, from [v0.2.0 release assets](https://github.com/obartra/proof-reducer/releases/tag/v0.2.0). Bundles contain a spec, report.json and gate/measurement receipts. They are sanitized renderings, not raw byte-identical receipts or compiled archives; historical hashes inside them continue to refer to original evidence. Large compiled data and caches must be regenerated from the pins to independently replay the result.

## SardMoreira scope reconciliation

One unchanged LeanLean counter was applied to the pinned baseline and both
fully patched outputs (Lean 4.36.0, commit `2786449d`). Comments, docstrings
and import commands are excluded in both. These are measurements under the
prior kernel policy; dependency-body revalidation is pending.

| Result | Scope | Baseline tokens | Output tokens | Saved tokens | Source commands, whole package |
|---|---|---:|---:|---:|---:|
| R010 | Target import closure, 19 files | 40,239 | 35,374 | 4,865 | 68 |
| R010 | Whole package, 23 files | 43,385 | 36,148 | 7,237 | 68 |
| Experimental merged path | Target import closure, 19 files | 40,239 | 35,169 | 5,070 | 69 |
| Experimental merged path | Whole package, 23 files | 43,385 | 35,943 | 7,442 | 69 |

Both paths remove 2,372 tokens outside the closure: 1,020 in
`SardMoreira/ConstantRank.lean`, 24 in `SardMoreira/MeasureNNReal.lean` and
1,328 in `SardMoreira/Unused.lean`. The merged path additionally removes
`FormalMultilinearSeries.compAlongOrderedFinpartition_sub_compAlongOrderedFinpartition_isBigO`
in `SardMoreira/ContDiff.lean`, saving 205 closure tokens. Thus the apparent
2,167-token discrepancy is 2,372 outside-closure tokens minus that 205-token
addition. Every R010 source-command span is included in the merged plan.
The ToMathlib patch is identical; the other directory patch differs by the
additional command. [Per-file counts and patch hashes](evidence/v03-sardmoreira-scope-reconciliation.json).

The matched warm timing pair compares the **current slow path** with the
merged path. Its 69 removals are not R010's 68, and the slow timing is not
a measurement of the v0.2 release.

Recounted source scopes, including both patch-mode line counts, are bound in
[the source-scope metrics](evidence/unattended-sard-source-scope-metrics.json).
Historical kernel receipts use the earlier policy. The stronger body/helper
policy is being validated separately; Batteries is currently BLOCKED by its
auxiliary-authority check and has no new accepted saving.
