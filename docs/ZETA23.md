# zeta23 · extract · 50 targets

The reduced project saves **116,262 of 1,101,088 target closure tokens (10.56%)**. All 50 statements matched exactly. This extract keeps the independent Lemma R tightness result and the 15 weaker forms of B to E, wrappers and corollaries omitted from the [earlier 34-target extract](ZETA23-34.md).

Every theorem that the project's [axiom audit](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/AUDIT.md) lists by its current name is a target or is used by one. Two duplicate names are not protected. `Zeta23.two_thirds_on_critical_line` and `Zeta23.two_thirds_on_critical_line_cumulative` in [`Unconditional.lean`](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23/Zeta23/Unconditional.lean) restate Theorem A for auditors, and nothing else in the project uses them. The `Solution` targets of the same names keep Theorem A.

## Size of the extract

Scope | Measure | Original | Reduced | Saved
---|---|---:|---:|---:
Target closure | Tokens | 1,101,088 | 984,826 | 116,262 (10.56%)
Target closure | Counted lines | 76,396 | 68,274 | 8,122 (10.63%)
Target closure | Compiled declarations including helpers | 9,920 | 8,598 | 1,322 (13.33%)
Target closure | Files | 316 | 316 | 0 (0.00%)
Whole package | Tokens | 1,151,257 | 986,713 | 164,544 (14.29%)
Whole package | Counted lines | 80,911 | 68,418 | 12,493 (15.44%)
Whole package | Files | 323 | 319 | 4 (1.24%)

The kernel gate accepted 793 source commands for removal. Compiled declaration counts include generated helpers, so the counts differ. The extract removed five files and added one entry module. Direct imports fell from 1,096 to 1,002. Whole-package totals include the target closure.

## Verification and cost

One run with compiled inputs present took 5 h 46 min 54 s elapsed, including 1 h 4 min 37 s paused. Peak RSS was 26.88 GiB and peak memory footprint was 30.93 GiB. The original and the reduced project passed the kernel gate, including the axiom, inventory and definition checks. This run used project output and did not run Comparator.

The 50 targets belong to 13 modules. Four of those modules import the others directly or transitively. Running `lake env leanchecker -v --fresh MODULE` for each of the four covered 10,805 distinct modules on each side, including dependencies. The rows overlap.

Fresh replay root | Modules on each side | Original (s) | Reduced (s)
---|---:|---:|---:
`Solution` | 10,679 | 852.46 | 838.77
`Solution.XiPrime` | 10,745 | 851.64 | 848.83
`Zeta23.PairCeiling.Signed` | 4,257 | 209.01 | 209.76
`Zeta23.ZeroSide.TightMult` | 4,296 | 242.26 | 243.96
**Total** | **10,805 distinct** | **2,155.37** | **2,141.33**

## Targets by defining module

### `Solution`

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

### `Solution.XiPrime`

- `xiPrime_zeros_in_open_critical_strip`
- `xiPrime_over_xi_re_pos`
- `xiPrime_simple_zeros_on_critical_line`
- `xiPrime_simple_zeros_on_critical_line_cumulative`
- `xiPrime_simple_zeros_on_critical_line_quartic`
- `xiPrime_simple_zeros_on_critical_line_quartic_cumulative`

### `Zeta23.Final`

- `Zeta23.thmB₀`
- `Zeta23.thmB₀_cumulative`
- `Zeta23.thmC₀`
- `Zeta23.thmC₀_cumulative`
- `Zeta23.thmB₀_Nsimple`

### `Zeta23.PairCeiling.CeilingLaw256`

- `Zeta23.PairCeiling.lawN256_rows`
- `Zeta23.PairCeiling.ceiling_law256`
- `Zeta23.PairCeiling.ceiling_law256_decimal`

### `Zeta23.PairCeiling.LawN256`

- `Zeta23.PairCeiling.LawN256_check`

### `Zeta23.PairCeiling.NearCUE`

- `Zeta23.PairCeiling.ceiling_nearCUE`

### `Zeta23.PairCeiling.Signed`

- `Zeta23.PairCeiling.ceiling_signed`
- `Zeta23.PairCeiling.ceiling_nearCUE_signed`
- `Zeta23.PairCeiling.ceiling_law256_signed`
- `Zeta23.PairCeiling.D1_nonneg_of_edgeNonneg`
- `Zeta23.PairCeiling.LawN256_edge`

### `Zeta23.PairCeiling.Stability`

- `Zeta23.PairCeiling.ceiling_stability`

### `Zeta23.ThmD.Final`

- `Zeta23.ThmD.thmD₀_simple`
- `Zeta23.ThmD.thmD₀_dist`
- `Zeta23.ThmD.thmD₀_simple_cumulative`
- `Zeta23.ThmD.thmD₀_dist_cumulative`

### `Zeta23.ThmDE.Final`

- `Zeta23.ThmDE.thmE_D₀_simple`
- `Zeta23.ThmDE.thmE_D₀_dist`

### `Zeta23.ThmE.Final`

- `Zeta23.ThmE.thmE_B₀`
- `Zeta23.ThmE.thmE_C₀`

### `Zeta23.Unconditional`

- `Zeta23.half_simple_on_critical_line`
- `Zeta23.three_quarters_distinct`

### `Zeta23.ZeroSide.TightMult`

- `Zeta23.ZeroSide.TightMult.lemmaR_tight`

## Reproduction

Use [proof-reducer at 8257ad8](https://github.com/obartra/proof-reducer/tree/8257ad813537d8f69a64c773546a4710b8de1446) and set `LEAN_SDK` to the Lean 4.33.0-rc2 toolchain directory. Run from the tool checkout with the pinned dependencies available.

```sh
git clone https://github.com/anthropics/formal-math.git input
git -C input checkout --detach 6bb031d7ecd6f25331359cd20e5d4333f389da9b
python3 -m stage1.v01 trim ./input/zeta23 --out ./reduced --merged --profile extract --trim-imports --timings --toolchain-dir "$LEAN_SDK" --jobs 5 --memory-gib 36 --max-seconds 32400 --baseline-seconds 21600 --max-run-bytes 100000000000 --build-growth-bytes 16000000000 --cache-dir ./clean-cache \
  --target two_thirds_on_critical_line \
  --target two_thirds_on_critical_line_cumulative \
  --target two_thirds_simple_on_critical_line \
  --target two_thirds_simple_on_critical_line_cumulative \
  --target five_sixths_distinct \
  --target five_sixths_distinct_cumulative \
  --target montgomery_taylor_on_critical_line \
  --target montgomery_taylor_simple_on_critical_line_mult \
  --target montgomery_taylor_simple_on_critical_line_mult_cumulative \
  --target montgomery_taylor_distinct_mult \
  --target montgomery_taylor_distinct_mult_cumulative \
  --target dirichlet_two_thirds_on_critical_line \
  --target dirichlet_two_thirds_simple_on_critical_line \
  --target dirichlet_five_sixths_distinct \
  --target dirichlet_montgomery_taylor_on_critical_line \
  --target dirichlet_montgomery_taylor_simple_on_critical_line_mult \
  --target dirichlet_montgomery_taylor_distinct_mult \
  --target xiPrime_zeros_in_open_critical_strip \
  --target xiPrime_over_xi_re_pos \
  --target xiPrime_simple_zeros_on_critical_line \
  --target xiPrime_simple_zeros_on_critical_line_cumulative \
  --target xiPrime_simple_zeros_on_critical_line_quartic \
  --target xiPrime_simple_zeros_on_critical_line_quartic_cumulative \
  --target Zeta23.PairCeiling.ceiling_stability \
  --target Zeta23.PairCeiling.ceiling_nearCUE \
  --target Zeta23.PairCeiling.lawN256_rows \
  --target Zeta23.PairCeiling.ceiling_law256 \
  --target Zeta23.PairCeiling.ceiling_law256_decimal \
  --target Zeta23.PairCeiling.ceiling_signed \
  --target Zeta23.PairCeiling.ceiling_nearCUE_signed \
  --target Zeta23.PairCeiling.ceiling_law256_signed \
  --target Zeta23.PairCeiling.D1_nonneg_of_edgeNonneg \
  --target Zeta23.PairCeiling.LawN256_check \
  --target Zeta23.PairCeiling.LawN256_edge \
  --target Zeta23.ZeroSide.TightMult.lemmaR_tight \
  --target 'Zeta23.thmB₀' \
  --target 'Zeta23.thmB₀_cumulative' \
  --target 'Zeta23.thmC₀' \
  --target 'Zeta23.thmC₀_cumulative' \
  --target 'Zeta23.ThmD.thmD₀_simple' \
  --target 'Zeta23.ThmD.thmD₀_dist' \
  --target 'Zeta23.ThmE.thmE_B₀' \
  --target 'Zeta23.ThmE.thmE_C₀' \
  --target 'Zeta23.ThmDE.thmE_D₀_simple' \
  --target 'Zeta23.ThmDE.thmE_D₀_dist' \
  --target 'Zeta23.ThmD.thmD₀_simple_cumulative' \
  --target 'Zeta23.ThmD.thmD₀_dist_cumulative' \
  --target Zeta23.half_simple_on_critical_line \
  --target Zeta23.three_quarters_distinct \
  --target 'Zeta23.thmB₀_Nsimple'
```

## Removed files

Five source files disappeared and the tool added one import entry point, `ProofReducerTrimmed.lean`. This accounts for the net reduction of four files.

| File | Role |
|---|---|
| `Zeta23.lean` | Umbrella imports for the original library. |
| `Zeta23/FromPNTPlus/Mathlib/Algebra/Notation/Support.lean` | Ported support identities. |
| `Zeta23/FromPNTPlus/MediumPNT.lean` | Ported prime number theorem and its estimates. |
| `Zeta23/FromPNTPlus/MellinCalculus.lean` | Ported Mellin transform lemmas. |
| `Zeta23/FromPNTPlus/SmoothExistence.lean` | Ported smooth cutoff construction. |
