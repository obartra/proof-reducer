# nonvanishing: reference classes (original PR B eligible population)

| Class | Original commands | Still present | Lines (original/live) | LeanLean tokens (original/live) |
|---|---:|---:|---:|---:|
| A | 2372 | 2339 | 39,994 / 39,143 | 625,006 / 611,096 |
| B | 142 | 142 | 1,419 / 1,419 | 19,496 / 19,496 |
| C | 4057 | 4052 | 73,045 / 72,716 | 1,119,002 / 1,113,649 |

A is the greatest removable fixpoint. B has only parser-authorized hint-list references in surviving commands. C includes non-hint/statement references, unresolved lexical homonyms, unrecognized syntax and observed generated-environment barriers. Counts include earlier PR B removals so the original populations remain 415 / 6,571. Live values alone are proposed now.

## Examples

### Class A

- `OAI.ShortDraft.eisenstein_ring_pid` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 8885; 5 lines, 37 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.eisensteinConj` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 9362; 2 lines, 18 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.eisenstein_norm_conj` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 9791; 5 lines, 33 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.eisenstein_mul_conj` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 9989; 4 lines, 44 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.dirichletTarget_iff_open_strip` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 11302; 14 lines, 111 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.cube_index_filter` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 11824; 8 lines, 62 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.mean_square_exponent` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 14881; 2 lines, 21 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.approximation_exponent` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 14966; 2 lines, 19 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.two_poisson_scale_substitution` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 17121; 21 lines, 305 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.two_poisson_budget` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 17904; 46 lines, 482 tokens; no surviving references after fixpoint.

### Class B

- `OAI.ShortDraftLocal.sextic_inversion_sum` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 23386; 22 lines, 312 tokens; hint:rw at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:596 → OAI.ShortDraftLocal.sextic_inversion_gaussSum.
- `OAI.ShortDraftLocal.sextic_inversion_gaussSum` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 24377; 6 lines, 95 tokens; hint:rw at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:603 → OAI.ShortDraftLocal.sextic_local_row.
- `OAI.ShortDraftLocal.sextic_local_row` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 24712; 8 lines, 142 tokens; hint:rw at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:734 → OAI.ShortDraftLocal.sextic_fourier_theta_row.
- `OAI.ShortDraftHeckeBridge.normFiberExpSum_mellin` — OAI/NumberTheory/DirichletL/Arithmetic/NormFiberMellin.lean byte 22687; 17 lines, 195 tokens; hint:rw at OAI/NumberTheory/DirichletL/Arithmetic/NormFiberMellin.lean:604 → OAI.ShortDraftHeckeBridge.normFiberMellin_eq_LSeries.
- `OAI.CanonicalRowCompletion.outsideCanonicalRow_zero_of_subunit` — OAI/NumberTheory/DirichletL/CubicSieve/CanonicalLogEnergy.lean byte 15876; 12 lines, 162 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/CanonicalLogEnergy.lean:374 → OAI.CanonicalRowCompletion.outsideCanonicalBin_eq_active.
- `OAI.CanonicalRowCompletion.outsideCanonicalRow_reopened_active` — OAI/NumberTheory/DirichletL/CubicSieve/CanonicalLogEnergy.lean byte 18330; 13 lines, 239 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/CanonicalLogEnergy.lean:476 → OAI.CanonicalRowCompletion.outsideCanonicalRow_reopened_binned.
- `OAI.CanonicalRowCompletion.outsideCanonicalBin_log_bins` — OAI/NumberTheory/DirichletL/CubicSieve/CanonicalLogEnergy.lean byte 22728; 9 lines, 111 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/CanonicalLogEnergy.lean:477 → OAI.CanonicalRowCompletion.outsideCanonicalRow_reopened_binned.
- `OAI.CanonicalRowCompletion.outsideCanonicalRow_reopened_binned` — OAI/NumberTheory/DirichletL/CubicSieve/CanonicalLogEnergy.lean byte 23259; 11 lines, 196 tokens; hint:rw at OAI/NumberTheory/DirichletL/Eisenstein/CoordinateLaplacian.lean:428 → OAI.CanonicalRowCompletion.outsideCanonicalRow_binned_energy.
- `OAI.CompletedGauss.completedResidualScale_eq_on_fiber` — OAI/NumberTheory/DirichletL/CubicSieve/ClosedRecursion.lean byte 34215; 5 lines, 56 tokens; hint:simp at OAI/NumberTheory/DirichletL/RowCompletion/PeriodicRows.lean:246 → OAI.CompletedGauss.completedBranchScale_eq_on_fiber.
- `OAI.SecondPassArithmetic.lowerCubeBin_mass_product` — OAI/NumberTheory/DirichletL/CubicSieve/CutoffOrders.lean byte 27588; 10 lines, 125 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/CutoffOrders.lean:587 → OAI.SecondPassArithmetic.canonicalPairBudget_normalized.

### Class C

- `OAI.ShortDraft.eisenstein_norm_eq_zero_iff` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 10424; 14 lines, 85 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean:218 → OAI.ShortDraftLatticeCount.qO_pos.
- `OAI.ShortDraft.DirichletTarget` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 10809; 4 lines, 54 tokens; term_or_other at OAI/NumberTheory/DirichletL/Hecke/NormFiberCharacters.lean:460 → OAI.ShortDraftHeckeBridge.dirichletTarget_of_ideal_base_change; term_or_other at OAI/NumberTheory/DirichletL/Mellin/CompactWeights.lean:398 → OAI.CompactScaleBridge.dirichletTarget_of_fixedTestPrimeMSConstants_concrete.
- `OAI.ShortDraft.dirichlet_target_of_one_le_re` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 11013; 5 lines, 59 tokens; term_or_other at OAI/NumberTheory/DirichletL/Hecke/NormFiberCharacters.lean:495 → OAI.ShortDraftHeckeBridge.dirichletTarget_of_ideal_base_change; term_or_other at OAI/NumberTheory/DirichletL/Mellin/CompactWeights.lean:406 → OAI.CompactScaleBridge.dirichletTarget_of_fixedTestPrimeMSConstants_concrete.
- `_private.OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates.0.OAI.ShortDraft.square_le_two_squares` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 12177; 8 lines, 100 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:319 → OAI.ShortDraft.finite_row_extraction.
- `OAI.ShortDraft.finite_row_extraction` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 12516; 30 lines, 354 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:338 → OAI.ShortDraft.complex_row_extraction.
- `OAI.ShortDraft.complex_row_extraction` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 13887; 19 lines, 264 tokens; term_or_other at OAI/NumberTheory/DirichletL/GaussSum/LocalProductAssembly.lean:279 → OAI.PowerExtraction.from_finite_sixth_power_rows; term_or_other at OAI/NumberTheory/DirichletL/GaussSum/QuadraticNormalization.lean:121 → OAI.PowerExtraction.from_finite_sixth_power_rows_with_constant; term_or_other at OAI/NumberTheory/DirichletL/PrimeRows/RationalApproximation.lean:306 → OAI.RationalPrimeExtraction.eventual_finite_extraction.
- `OAI.ShortDraft.zero_free_of_analytic_identity` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 15047; 22 lines, 292 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:393 → OAI.ShortDraft.zero_free_of_regularized_analytic_identity; term_or_other at OAI/NumberTheory/DirichletL/Mellin/LocalNonvanishing.lean:225 → OAI.ShortDraftHeckeBridge.pair_zero_free_of_normFiber_continuation.
- `OAI.ShortDraft.zero_free_of_regularized_analytic_identity` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 16107; 21 lines, 254 tokens; term_or_other at OAI/NumberTheory/DirichletL/Mellin/LocalNonvanishing.lean:281 → OAI.ShortDraftHeckeBridge.pair_zero_free_of_normFiber_continuation_principal_left.
- `OAI.ShortDraftLocal.sextic_fourier_theta_row` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 28932; 33 lines, 366 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinEmbedding.lean:499 → OAI.ActualEisensteinCubic.canonical_A5_jone.
- `OAI.ConcreteBreveE.gauss_sum_breveE_actual_O` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinEmbedding.lean byte 10991; 23 lines, 252 tokens; term_or_other at OAI/NumberTheory/DirichletL/GaussSum/SexticNormalization.lean:231 → OAI.ActualEisensteinCubic.breveGamma2Product_crt; other:potential_generated_realization at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinEmbedding.lean:322 → OAI.ConcreteTraceCRT.eisTraceModChar; other:potential_generated_realization at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinEmbedding.lean:318 → OAI.ConcreteTraceCRT.eisTraceProdChar.

## Historical PR B outcomes

| Class | Prior final outcome | Commands |
|---|---|---:|
| A | withdrawn at search bound; necessity unproved | 2324 |
| A | accepted | 33 |
| A | failed module; command isolation unfinished | 15 |
| B | withdrawn at search bound; necessity unproved | 141 |
| B | failed module; command isolation unfinished | 1 |
| C | withdrawn at search bound; necessity unproved | 4016 |
| C | failed module; command isolation unfinished | 36 |
| C | accepted | 5 |

These are final historical ledger categories, not a claim that every member of a failed module/batch was individually necessary. The raw crosswalk is in `historical-outcomes.json.gz`. Contextual single-change generated `congr_simp` failures have SHA-bound passing controls and are retained as C. The syntactic graph cannot otherwise predict changes in elaborator-generated realizations absent from final proof dependencies.
