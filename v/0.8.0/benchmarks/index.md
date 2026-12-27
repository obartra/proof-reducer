# Benchmarks

These measurements count tokens removed from the targets’ files and their local imports. NFWeakPartition used `cleanup`. The other four runs used `extract`.

## Tokens removed

### NFWeakPartition `cleanup`

6.60%  1,004,244 of 15,206,059 tokens   10,874 declarations   

`LeanPool.NFWeakPartition.Submission.problem_NF_proves_not_WPP`

`NFChoice.Foundation.NFStandard.NF_proves_not_WPP`

`NFChoice.Foundation.NFStandard.models_NF_iff_literalHailperinNF`

`NFChoice.Foundation.NFStandard.nf_literalHailperin_deductivelyEquivalent`

`NFChoice.Foundation.NFStandard.models_NF_iff_HailperinNF`

`NFChoice.Foundation.NFStandard.nf_hailperin_deductivelyEquivalent`

[Checks and exact command](https://obartra.github.io/proof-reducer/v/0.8.0/benchmarks/nfweakpartition/) · [Report accuracy](https://obartra.github.io/proof-reducer/v/0.8.0/benchmarks/accuracy/)

### Batteries

35.0%  2,700 of 7,719 tokens   46 commands   

`List.headD_eq_head?` · for this theorem only

### SardMoreira

12.6%  5,070 of 40,239 tokens   69 commands   

`dimH_image_le_sardMoreiraBound_of_finrank_le` · for this theorem only

### zeta23

10.6%  116,262 of 1,101,088 tokens   793 commands   

### 50 targets · includes Lemma R tightness and weaker forms of B to E

`two_thirds_on_critical_line`

`two_thirds_on_critical_line_cumulative`

`two_thirds_simple_on_critical_line`

`two_thirds_simple_on_critical_line_cumulative`

`five_sixths_distinct`

`five_sixths_distinct_cumulative`

`montgomery_taylor_on_critical_line`

`montgomery_taylor_simple_on_critical_line_mult`

`montgomery_taylor_simple_on_critical_line_mult_cumulative`

`montgomery_taylor_distinct_mult`

`montgomery_taylor_distinct_mult_cumulative`

`dirichlet_two_thirds_on_critical_line`

`dirichlet_two_thirds_simple_on_critical_line`

`dirichlet_five_sixths_distinct`

`dirichlet_montgomery_taylor_on_critical_line`

`dirichlet_montgomery_taylor_simple_on_critical_line_mult`

`dirichlet_montgomery_taylor_distinct_mult`

`xiPrime_zeros_in_open_critical_strip`

`xiPrime_over_xi_re_pos`

`xiPrime_simple_zeros_on_critical_line`

`xiPrime_simple_zeros_on_critical_line_cumulative`

`xiPrime_simple_zeros_on_critical_line_quartic`

`xiPrime_simple_zeros_on_critical_line_quartic_cumulative`

`Zeta23.thmB₀`

`Zeta23.thmB₀_cumulative`

`Zeta23.thmC₀`

`Zeta23.thmC₀_cumulative`

`Zeta23.thmB₀_Nsimple`

`Zeta23.PairCeiling.lawN256_rows`

`Zeta23.PairCeiling.ceiling_law256`

`Zeta23.PairCeiling.ceiling_law256_decimal`

`Zeta23.PairCeiling.LawN256_check`

`Zeta23.PairCeiling.ceiling_nearCUE`

`Zeta23.PairCeiling.ceiling_signed`

`Zeta23.PairCeiling.ceiling_nearCUE_signed`

`Zeta23.PairCeiling.ceiling_law256_signed`

`Zeta23.PairCeiling.D1_nonneg_of_edgeNonneg`

`Zeta23.PairCeiling.LawN256_edge`

`Zeta23.PairCeiling.ceiling_stability`

`Zeta23.ThmD.thmD₀_simple`

`Zeta23.ThmD.thmD₀_dist`

`Zeta23.ThmD.thmD₀_simple_cumulative`

`Zeta23.ThmD.thmD₀_dist_cumulative`

`Zeta23.ThmDE.thmE_D₀_simple`

`Zeta23.ThmDE.thmE_D₀_dist`

`Zeta23.ThmE.thmE_B₀`

`Zeta23.ThmE.thmE_C₀`

`Zeta23.half_simple_on_critical_line`

`Zeta23.three_quarters_distinct`

`Zeta23.ZeroSide.TightMult.lemmaR_tight`

17 Solution, 6 ξ′, 11 PairCeiling, Lemma R tightness and 15 related forms of B to E.[Reduced project, checks and command](https://github.com/obartra/proof-reducer/blob/main/docs/ZETA23.md)

### MarkoffModP

20.4%  209,862 of 1,030,553 tokens   1,783 commands   

### 14 targets · strong approximation for the Markoff surface

`BGS.Markoff.eventually_strongApproximationAt`

`BGS.Markoff.markoffReduction_surjective_of_concreteExplicitBound`

`BGS.Markoff.markoffReduction_surjective_of_concretePreliminaryBound`

`BGS.Markoff.reduction_surjective_of_explicitBound`

`BGS.Markoff.theoremOneStatement`

`BGS.Markoff.theoremTwoStatement`

`BGS.Markoff.prime_dvd_puncturedGammaOrbit_ncard`

`BGS.NumberTheory.card_divisors_pred_mul_card_divisors_succ_of_odd`

`BGS.NumberTheory.card_divisors_pow_twenty_le_weighted_constant_mul_sq`

`BGS.NumberTheory.card_divisors_pred_add_card_divisors_succ_pow_twenty_le`

`Challenge.markoff_reduction_surjective_of_large_prime`

`LeanPool.MarkoffModP.Submission.problem_reduction_surjective_of_explicitBound`

`BGS.Markoff.strongApproximationAt_iff_markoffReduction_surjective`

`BGS.CorvajaZannier.exists_det_one_frobeniusSubfield_columnMatrix_negativeOrdersPairwiseDistinct_of_perfect_residue`

[Reduced project, patches, checks and command](https://github.com/obartra/proof-reducer/blob/main/docs/MARKOFFMODP.md)

Batteries and SardMoreira · [Token counts](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/releases/v0.5.0.md) · [Source commands removed](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/releases/v0.5.1.md) · [Kernel checks](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/releases/v0.4.0.md)

For the 50-target zeta23 `extract`, peak RSS was 26.88 GiB and peak memory footprint was 30.93 GiB. This single run reused compiled inputs. Both fresh replays passed. This extract retains the weaker forms of B to E and the independent tightness result `lemmaR_tight`.

Each percentage counts deletions within the target modules and their imports in the same package. It excludes whole modules removed during extraction and external dependencies. The [token counter](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/METHOD.md#leanlean-token-metric-and-scopes) skips comments, docstrings and imports.

An earlier test on 17 targets found [3 more names](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/releases/v0.5.0.md) that could be removed from zeta23.

[How the SardMoreira counts differ →](https://obartra.github.io/proof-reducer/v/0.8.0/benchmarks/sardmoreira/)

## Historical results

These historical `extract` runs predate the profile flag. Each [result ID](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md) identifies an earlier run. Where an ID appears twice, the rows describe different parts of the same run.

[R006](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#weak-and-failed-results) is an upper bound. [R007](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#weak-and-failed-results) checked rebuilt modules, but baseline replay remained incomplete. The [original archive checkpoints](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/README.md#results) were retired. Experimental folding falls outside `trim`.

### R001 · Nonvanishing package → import closure

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[189,309 → 2,924](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[27,659,537 → 441,096](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[437,103,926 → 5,842,590](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R001-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R001 · Nonvanishing closure declarations

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[2,924 → 2,924](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[441,096 → 338,757](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[5,842,590 → 4,268,818](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R001-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R002 · Readable GRH closure declarations

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[803 → 803](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[299,902 → 298,537](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[4,512,645 → 4,492,258](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R002-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R003 · zeta23 package → import closure

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[323 → 190](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[80,911 → 48,950](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[1,151,257 → 677,650](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R003-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R003 · zeta23 closure declarations

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[190 → 190](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[48,950 → 43,809](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[677,650 → 605,192](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R003-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R004 · DeepMind package → import closure

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[7,479 → 67](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[4,809,582 → 17,705](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[63,035,047 → 205,365](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R004-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R004 · DeepMind closure declarations

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[67 → 67](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[17,705 → 17,705](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[205,365 → 205,365](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R004-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R005 · Batteries package → import closure

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[270 → 1](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[20,548 → 495](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[229,700 → 7,719](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R005-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R005 · Batteries closure declarations

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[1 → 1](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[495 → 453](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[7,719 → 7,010](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R005-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R006 · RH archive outside source-constant cone

[measurement only · upper bound](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[17,777 modules](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[1,271,622 outside-cone lines](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[19,809,807 / 237,123,043 (8.35%)](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R006-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R007 · RH archive A005 root-package component

[rebuilt-kernel · not kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[−71](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[−4,534](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[−74,838](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R007-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R008 · Nonvanishing closure Stage 2, after R001

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[2,924 → 2,924](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[338,757 → 338,452](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[4,268,818 → 4,251,027](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R008-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R009 · GRH closure Stage 2, after R002

[kernel](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[803 → 803](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[298,537 → 298,503](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[4,492,258 → 4,485,418](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R009-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R010 · SardMoreira whole-package patches

[kernel · 68 commands, 2 patches](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[23 → 23](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[3,823 → 3,247](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[43,385 → 36,148](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R010-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R010 · SardMoreira closure within the same patches

[kernel · same 68 commands, 2 patches](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[19 → 19](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[3,513 → 3,128](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[40,239 → 35,374](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R010-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

### R011 · Community RH baseline

[failed baseline · no patches](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Files

[unavailable](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Lines

[unavailable](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

Tokens

[unavailable](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md)

[Download evidence ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R011-evidence.tar.gz) · [Source pins ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RESULTS.md#pins-and-targets)

## Evidence archives

Each archive contains the run specification and sanitized records. Check its SHA-256 against the [asset registry](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/evidence/results/registry.json). To replay the proof you’ll need to rebuild from the original inputs, where those are still available.

[Timing conditions and limitations ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/PERFORMANCE.md) · [Tests for missed deletions ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/RECALL.md)

[Verify a result →](https://obartra.github.io/proof-reducer/v/0.8.0/verification/)
