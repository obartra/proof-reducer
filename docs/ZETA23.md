# zeta23 · extract · reduced project

The 34 targets retained 973,649 of 1,099,852 closure tokens. The reduction was 126,203 tokens (11.47%) and 8,719 counted lines (11.43%). The output is a separate project.

**Scope matters.** The extract drops `Zeta23.ZeroSide.TightMult.lemmaR_tight`. This [independent result](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/README.md#what-is-proved) establishes tightness of the rank–trace bound. The retained theorems do not imply it.

The retained theorems **do imply the weaker Cauchy–Schwarz forms of B to E**. They give larger lower bounds for the same counts. The extract removes the separate proofs below. The first four rows cover the ten library declarations in the [audit](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/AUDIT.md). The last three cover additional cumulative forms, [alternate names](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/Unconditional.lean) and a corollary that counts simple zeros throughout the strip, which include those on the critical line.

| Result | Removed declarations |
|---|---|
| B | `Zeta23.thmB₀`, `Zeta23.thmB₀_cumulative` |
| C | `Zeta23.thmC₀`, `Zeta23.thmC₀_cumulative` |
| D | `Zeta23.ThmD.thmD₀_simple`, `Zeta23.ThmD.thmD₀_dist` |
| E | `Zeta23.ThmE.thmE_B₀`, `Zeta23.ThmE.thmE_C₀`, `Zeta23.ThmDE.thmE_D₀_simple`, `Zeta23.ThmDE.thmE_D₀_dist` |
| D, cumulative | `Zeta23.ThmD.thmD₀_simple_cumulative`, `Zeta23.ThmD.thmD₀_dist_cumulative` |
| B and C, alternate names | `Zeta23.half_simple_on_critical_line`, `Zeta23.three_quarters_distinct` |
| B, simple zeros anywhere in the strip | `Zeta23.thmB₀_Nsimple` |

The ten old unqualified challenge names in the audit had already been retired upstream. They are not counted as deletions. The two namespaced Theorem A wrappers in `Unconditional.lean` also disappeared, but the corresponding target statements are identical in strength and are outside this list. The earlier 549-command measurement covered only 17 targets and is superseded for this comparison.

Scope | Measure | Before | After | Saved
---|---|---:|---:|---:
Target closure | Tokens | 1,099,852 | 973,649 | 126,203 (11.47%)
Target closure | Lines | 76,315 | 67,596 | 8,719 (11.43%)
Target closure | Declarations | 9,902 | 8,521 | 1,381 (13.95%)
Target closure | Files | 315 | 315 | 0 (0.00%)
Whole package | Tokens | 1,151,257 | 973,649 | 177,608 (15.43%)
Whole package | Lines | 80,911 | 67,603 | 13,308 (16.45%)
Whole package | Declarations | incomplete inventory | — | —
Whole package | Files | 323 | 316 | 7 (2.17%)

The selection accepted 850 source commands. The compiled declaration count also reflects generated helpers. Explicit imports fell from 1,094 to 1,000. Counted lines exclude comments and blank lines. Whole-package declaration counts are unavailable because the compiled inventory is incomplete outside the closure.

## Single run with compiled inputs present

Peak values take the higher sample from the trim tool and its supervisor for each metric. The tool recorded 29,420,732,416 bytes RSS and the supervisor recorded 33,877,298,120 bytes of footprint. These are separate measurements. Wall time includes pauses. Stage clocks are sampled independently.

Stage | Wall s | Running s | Paused s | Peak RSS GiB | Peak footprint GiB
---|---:|---:|---:|---:|---:
Trim | 18426.38 | 12218.49 | 6207.90 | 27.40 | 31.55
Original fresh replay | 2866.03 | 2865.99 | 0.04 | 9.05 | 2.18
Reduced fresh replay | 3033.41 | 3033.45 | 0.00 | 9.07 | 2.20
Overall | 24326.17 | 18117.92 | 6207.94 | 27.40 | 31.55

Both projects passed the kernel gate. Target statements matched exactly and the data identity check passed. The additional stock fresh checks below cover seven target modules per project. Module counts deduplicate shared imports within each project. Run the first group in the original project and the second in the reduced project. Comparator was not run.

### Original · 10,804 distinct modules across fresh replays

```sh
lake env leanchecker -v --fresh Solution
lake env leanchecker -v --fresh Solution.XiPrime
lake env leanchecker -v --fresh Zeta23.PairCeiling.CeilingLaw256
lake env leanchecker -v --fresh Zeta23.PairCeiling.LawN256
lake env leanchecker -v --fresh Zeta23.PairCeiling.NearCUE
lake env leanchecker -v --fresh Zeta23.PairCeiling.Signed
lake env leanchecker -v --fresh Zeta23.PairCeiling.Stability
```

### Reduced · 10,804 distinct modules across fresh replays

```sh
lake env leanchecker -v --fresh Solution
lake env leanchecker -v --fresh Solution.XiPrime
lake env leanchecker -v --fresh Zeta23.PairCeiling.CeilingLaw256
lake env leanchecker -v --fresh Zeta23.PairCeiling.LawN256
lake env leanchecker -v --fresh Zeta23.PairCeiling.NearCUE
lake env leanchecker -v --fresh Zeta23.PairCeiling.Signed
lake env leanchecker -v --fresh Zeta23.PairCeiling.Stability
```

## Targets by source

### `comparator.json`

- `two_thirds_on_critical_line`
- `two_thirds_on_critical_line_cumulative`
- `two_thirds_simple_on_critical_line`
- `two_thirds_simple_on_critical_line_cumulative`
- `five_sixths_distinct`
- `five_sixths_distinct_cumulative`
- `montgomery_taylor_on_critical_line`
- `montgomery_taylor_simple_on_critical_line_mult`
- `montgomery_taylor_simple_on_critical_line_mult_cumulative`
- `montgomery_taylor_distinct_mult`
- `montgomery_taylor_distinct_mult_cumulative`
- `dirichlet_two_thirds_on_critical_line`
- `dirichlet_two_thirds_simple_on_critical_line`
- `dirichlet_five_sixths_distinct`
- `dirichlet_montgomery_taylor_on_critical_line`
- `dirichlet_montgomery_taylor_simple_on_critical_line_mult`
- `dirichlet_montgomery_taylor_distinct_mult`

### `comparator-xiprime.json`

- `xiPrime_zeros_in_open_critical_strip`
- `xiPrime_over_xi_re_pos`
- `xiPrime_simple_zeros_on_critical_line`
- `xiPrime_simple_zeros_on_critical_line_cumulative`
- `xiPrime_simple_zeros_on_critical_line_quartic`
- `xiPrime_simple_zeros_on_critical_line_quartic_cumulative`

### `scripts/PrintAxioms/PairCeiling.lean`

- `Zeta23.PairCeiling.ceiling_stability`
- `Zeta23.PairCeiling.ceiling_nearCUE`
- `Zeta23.PairCeiling.lawN256_rows`
- `Zeta23.PairCeiling.ceiling_law256`
- `Zeta23.PairCeiling.ceiling_law256_decimal`
- `Zeta23.PairCeiling.ceiling_signed`
- `Zeta23.PairCeiling.ceiling_nearCUE_signed`
- `Zeta23.PairCeiling.ceiling_law256_signed`
- `Zeta23.PairCeiling.D1_nonneg_of_edgeNonneg`
- `Zeta23.PairCeiling.LawN256_check`
- `Zeta23.PairCeiling.LawN256_edge`

## Reproduction

Use proof-reducer at `210e7bc5d761c11cc446735eea9922241b6dc4ea` with Lean 4.33.0-rc2. From that checkout, set LEAN_SDK to the pinned Lean installation. The measured run reused a compiled Lake build and ran all checks again.

```sh
git clone https://github.com/anthropics/formal-math.git ./input
git -C ./input checkout --detach 6bb031d7ecd6f25331359cd20e5d4333f389da9b
python3 -m stage1.v01 trim ./input/zeta23 --out ./reduced --merged --profile extract --trim-imports --timings --toolchain-dir "$LEAN_SDK" --jobs 5 --memory-gib 36 --max-seconds 21600 --baseline-seconds 21600 --max-run-bytes 100000000000 --build-growth-bytes 16000000000 --cache-dir ./compiler-cache --target two_thirds_on_critical_line --target two_thirds_on_critical_line_cumulative --target two_thirds_simple_on_critical_line --target two_thirds_simple_on_critical_line_cumulative --target five_sixths_distinct --target five_sixths_distinct_cumulative --target montgomery_taylor_on_critical_line --target montgomery_taylor_simple_on_critical_line_mult --target montgomery_taylor_simple_on_critical_line_mult_cumulative --target montgomery_taylor_distinct_mult --target montgomery_taylor_distinct_mult_cumulative --target dirichlet_two_thirds_on_critical_line --target dirichlet_two_thirds_simple_on_critical_line --target dirichlet_five_sixths_distinct --target dirichlet_montgomery_taylor_on_critical_line --target dirichlet_montgomery_taylor_simple_on_critical_line_mult --target dirichlet_montgomery_taylor_distinct_mult --target xiPrime_zeros_in_open_critical_strip --target xiPrime_over_xi_re_pos --target xiPrime_simple_zeros_on_critical_line --target xiPrime_simple_zeros_on_critical_line_cumulative --target xiPrime_simple_zeros_on_critical_line_quartic --target xiPrime_simple_zeros_on_critical_line_quartic_cumulative --target Zeta23.PairCeiling.ceiling_stability --target Zeta23.PairCeiling.ceiling_nearCUE --target Zeta23.PairCeiling.lawN256_rows --target Zeta23.PairCeiling.ceiling_law256 --target Zeta23.PairCeiling.ceiling_law256_decimal --target Zeta23.PairCeiling.ceiling_signed --target Zeta23.PairCeiling.ceiling_nearCUE_signed --target Zeta23.PairCeiling.ceiling_law256_signed --target Zeta23.PairCeiling.D1_nonneg_of_edgeNonneg --target Zeta23.PairCeiling.LawN256_check --target Zeta23.PairCeiling.LawN256_edge
```

## Removed files

Eight source files disappeared and the tool added one import entry point, `ProofReducerTrimmed.lean`. This accounts for the net reduction of seven files.

| File | Role |
|---|---|
| `Challenge.lean` | Statement templates for the first 17 results. Their proofs remain in the solution. |
| `Challenge/XiPrime.lean` | Six ξ′ statement templates. Their proofs remain in the solution. |
| `Zeta23.lean` | Umbrella imports for the original library. |
| `Zeta23/ZeroSide/TightMult.lean` | Independent tightness result cited in the paper’s appendix. |
| `Zeta23/FromPNTPlus/Mathlib/Algebra/Notation/Support.lean` | Ported support identities. |
| `Zeta23/FromPNTPlus/MediumPNT.lean` | Ported prime number theorem and its estimates. |
| `Zeta23/FromPNTPlus/MellinCalculus.lean` | Ported Mellin transform lemmas. |
| `Zeta23/FromPNTPlus/SmoothExistence.lean` | Ported smooth cutoff construction. |

## Twenty largest removed proofs

Ordered by Lean token count for theorem and lemma commands. For whole-file cuts the review used source boundaries between top-level commands. Names under `FromPNTPlus` belong to ported library code. A proof can be valuable independently of these 34 targets.

| Declaration | Original source |
|---|---|
| `MediumPNT` | [Zeta23/FromPNTPlus/MediumPNT.lean#3159](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L3159) |
| `I4Bound` | [Zeta23/FromPNTPlus/MediumPNT.lean#2498](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L2498) |
| `Zeta23.WeilEF.zeta_logDeriv_partial_fraction_explicit` | [Zeta23/WeilEF/Effective.lean#56](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/WeilEF/Effective.lean#L56) |
| `SmoothedChebyshevClose_aux` | [Zeta23/FromPNTPlus/MediumPNT.lean#303](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L303) |
| `I1Bound` | [Zeta23/FromPNTPlus/MediumPNT.lean#1422](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L1422) |
| `I3Bound` | [Zeta23/FromPNTPlus/MediumPNT.lean#2198](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L2198) |
| `Zeta23.ThmE.thmE_BC_core` | [Zeta23/ThmE/AssemblyQ.lean#417](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/ThmE/AssemblyQ.lean#L417) |
| `Zeta23.Assembly.thmBC_core_err` | [Zeta23/Assembly.lean#1371](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/Assembly.lean#L1371) |
| `log_pow_over_xsq_integral_bounded` | [Zeta23/FromPNTPlus/MediumPNT.lean#1948](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L1948) |
| `W21_approximation` | [Zeta23/FromPNTPlus/Sobolev.lean#239](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/Sobolev.lean#L239) |
| `I5Bound` | [Zeta23/FromPNTPlus/MediumPNT.lean#2901](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L2901) |
| `SmoothedChebyshevPull2` | [Zeta23/FromPNTPlus/MediumPNT.lean#1072](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L1072) |
| `SmoothedChebyshevPull1` | [Zeta23/FromPNTPlus/MediumPNT.lean#840](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L840) |
| `Zeta23.ThmE.chebyshevMertensCoprimeBounded` | [Zeta23/ThmE/ChebCoprime.lean#292](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/ThmE/ChebCoprime.lean#L292) |
| `ZetaDerivUpperBnd'` | [Zeta23/FromPNTPlus/ZetaBounds.lean#1709](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/ZetaBounds.lean#L1709) |
| `Zeta23.PrimeSide.calE1_maj_bound_L` | [Zeta23/PrimeSideA/EndsE1.lean#725](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/PrimeSideA/EndsE1.lean#L725) |
| `Zeta23.WeilEF.zeta_local_count_box` | [Zeta23/WeilEF/Effective.lean#762](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/WeilEF/Effective.lean#L762) |
| `I2Bound` | [Zeta23/FromPNTPlus/MediumPNT.lean#1769](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/MediumPNT.lean#L1769) |
| `Zeta23.ThmD.cStar_lipschitzOn` | [Zeta23/ThmD/Functional.lean#120](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/ThmD/Functional.lean#L120) |
| `ZetaInvBound2` | [Zeta23/FromPNTPlus/ZetaBounds.lean#2093](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/FromPNTPlus/ZetaBounds.lean#L2093) |
