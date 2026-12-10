# nonvanishing: reference classes (original PR B eligible population)

| Class | Original commands | Still present | Lines (original/live) | LeanLean tokens (original/live) |
|---|---:|---:|---:|---:|
| A | 5642 | 5609 | 101,954 / 101,103 | 1,567,681 / 1,553,771 |
| B | 71 | 71 | 547 / 547 | 7,703 / 7,703 |
| C | 858 | 853 | 11,957 / 11,628 | 188,120 / 182,767 |

A is the greatest removable fixpoint. B has only parser-authorized hint-list references in surviving commands. C includes non-hint/statement references, unresolved lexical homonyms, unrecognized syntax and observed generated-environment barriers. Counts include earlier PR B removals so the original populations remain 415 / 6,571. Live values alone are proposed now.

## Examples

### Class A

- `OAI.ShortDraft.eisenstein_ring_pid` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 8885; 5 lines, 37 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.eisensteinConj` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 9362; 2 lines, 18 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.eisenstein_norm_conj` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 9791; 5 lines, 33 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.eisenstein_mul_conj` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 9989; 4 lines, 44 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.DirichletTarget` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 10809; 4 lines, 54 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.dirichlet_target_of_one_le_re` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 11013; 5 lines, 59 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.dirichletTarget_iff_open_strip` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 11302; 14 lines, 111 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.cube_index_filter` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 11824; 8 lines, 62 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.mean_square_exponent` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 14881; 2 lines, 21 tokens; no surviving references after fixpoint.
- `OAI.ShortDraft.approximation_exponent` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 14966; 2 lines, 19 tokens; no surviving references after fixpoint.

### Class B

- `OAI.SecondPassArithmetic.secondNormalizedExpansionWeight_after_scale` — OAI/NumberTheory/DirichletL/CubicSieve/ConjugateProfiles.lean byte 24014; 18 lines, 294 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/ConjugateProfiles.lean:557 → OAI.SecondPassArithmetic.secondNormalizedExpansionWeight_norm_le.
- `OAI.SecondPassArithmetic.paddedCanonicalRatio` — OAI/NumberTheory/DirichletL/CubicSieve/DensityBudgets.lean byte 28625; 3 lines, 62 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/DensityBudgets.lean:651 → OAI.SecondPassArithmetic.canonical_retained_scale_closure.
- `OAI.SecondPassArithmetic.canonicalRatio_exp_loss` — OAI/NumberTheory/DirichletL/CubicSieve/DensityBudgets.lean byte 29450; 3 lines, 41 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/DensityBudgets.lean:711 → OAI.SecondPassArithmetic.canonical_retained_unpadded_closure.
- `OAI.SecondPassArithmetic.childLabelRotation_norm` — OAI/NumberTheory/DirichletL/CubicSieve/LogSeparation.lean byte 25280; 5 lines, 74 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/LogSeparation.lean:588 → OAI.SecondPassArithmetic.idealChildRow_energy_le_canonical.
- `OAI.SecondPassArithmetic.idealChildRow_eq_rotated` — OAI/NumberTheory/DirichletL/CubicSieve/LogSeparation.lean byte 26731; 7 lines, 106 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/LogSeparation.lean:595 → OAI.SecondPassArithmetic.idealChildRow_energy_le_canonical.
- `OAI.FirstPassCubeLabels.cubeActiveSupport_swap` — OAI/NumberTheory/DirichletL/CubicSieve/RadialWindows.lean byte 7227; 8 lines, 102 tokens; hint:simp at OAI/NumberTheory/DirichletL/CubicSieve/DualZeroMode.lean:609 → OAI.SecondPassArithmetic.canonicalFirstFrequencyRadius_eq_global.
- `OAI.SecondPassArithmetic.normPhase_add` — OAI/NumberTheory/DirichletL/CubicSieve/ReopeningSeparation.lean byte 4031; 5 lines, 49 tokens; hint:simp at OAI/NumberTheory/DirichletL/CubicSieve/ReopeningSeparation.lean:129 → OAI.SecondPassArithmetic.normHeightTwist_twice.
- `OAI.SecondPassArithmetic.normHeightTwist_twice` — OAI/NumberTheory/DirichletL/CubicSieve/ReopeningSeparation.lean byte 4920; 3 lines, 43 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/ReopeningSeparation.lean:257 → OAI.SecondPassIntegration.childEnergy_previousNormHeight; hint:simp at OAI/NumberTheory/DirichletL/Eisenstein/CoordinateLaplacian.lean:281 → OAI.SecondPassIntegration.densityChildEnergy_from_canonical_state; hint:simp at OAI/NumberTheory/DirichletL/Eisenstein/CoordinateLaplacian.lean:287 → OAI.SecondPassIntegration.densityChildEnergy_from_canonical_state.
- `OAI.SecondPassArithmetic.fixedChildRow_secondTest_normPhase` — OAI/NumberTheory/DirichletL/CubicSieve/ReopeningSeparation.lean byte 9052; 13 lines, 146 tokens; hint:simp_rw at OAI/NumberTheory/DirichletL/CubicSieve/ReopeningSeparation.lean:247 → OAI.SecondPassIntegration.childEnergy_normHeight.
- `OAI.SecondPassIntegration.childEnergy_normHeight` — OAI/NumberTheory/DirichletL/CubicSieve/ReopeningSeparation.lean byte 10128; 9 lines, 130 tokens; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/CanonicalLogEnergy.lean:107 → OAI.SecondPassIntegration.childEnergy_le_canonicalLogEnergy; hint:rw at OAI/NumberTheory/DirichletL/CubicSieve/ReopeningSeparation.lean:256 → OAI.SecondPassIntegration.childEnergy_previousNormHeight.

### Class C

- `OAI.ShortDraft.eisenstein_norm_eq_zero_iff` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 10424; 14 lines, 85 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean:218 → OAI.ShortDraftLatticeCount.qO_pos.
- `_private.OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates.0.OAI.ShortDraft.square_le_two_squares` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 12177; 8 lines, 100 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:319 → OAI.ShortDraft.finite_row_extraction.
- `OAI.ShortDraft.finite_row_extraction` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 12516; 30 lines, 354 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:338 → OAI.ShortDraft.complex_row_extraction.
- `OAI.ShortDraft.complex_row_extraction` — OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean byte 13887; 19 lines, 264 tokens; term_or_other at OAI/NumberTheory/DirichletL/GaussSum/QuadraticNormalization.lean:121 → OAI.PowerExtraction.from_finite_sixth_power_rows_with_constant.
- `OAI.CompletedGauss.columnWeight_zero_of_mask` — OAI/NumberTheory/DirichletL/Arithmetic/IdealMobius.lean byte 23244; 3 lines, 44 tokens; unresolved_lexical_reference at OAI/NumberTheory/DirichletL/RowCompletion/SupportBounds.lean:101 → OAI.CanonicalRowCompletion.columnWeight_zero_of_mask.
- `OAI.ShortDraftLatticeCount.qO_pos` — OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean byte 7809; 10 lines, 102 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean:235 → OAI.ShortDraftLatticeCount.qNat_pos.
- `OAI.ShortDraftLatticeCount.qNat_pos` — OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean byte 8394; 5 lines, 37 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean:247 → OAI.ShortDraftLatticeCount.finite_multiples_count.
- `OAI.ShortDraftLatticeCount.finite_multiples_count` — OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean byte 8551; 17 lines, 182 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean:369 → OAI.ShortDraftLatticeCount.finite_divisible_count.
- `OAI.ShortDraftLatticeCount.finite_divisible_count` — OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean byte 12523; 29 lines, 264 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean:487 → OAI.ActualEisensteinCubic.prime_sixth_row_approx.
- `OAI.ActualEisensteinCubic.prime_sixth_row_approx` — OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean byte 17280; 35 lines, 375 tokens; term_or_other at OAI/NumberTheory/DirichletL/Arithmetic/LatticeCount.lean:517 → OAI.ActualEisensteinCubic.prime_sixth_row_approx_maximal.

## Historical PR B outcomes

| Class | Prior final outcome | Commands |
|---|---|---:|
| A | withdrawn at search bound; necessity unproved | 5570 |
| A | failed module; command isolation unfinished | 39 |
| A | accepted | 33 |
| B | withdrawn at search bound; necessity unproved | 70 |
| B | failed module; command isolation unfinished | 1 |
| C | withdrawn at search bound; necessity unproved | 841 |
| C | accepted | 5 |
| C | failed module; command isolation unfinished | 12 |

These are final historical ledger categories, not a claim that every member of a failed module/batch was individually necessary. The raw crosswalk is in `historical-outcomes.json.gz`. Contextual single-change generated `congr_simp` failures have SHA-bound passing controls and are retained as C. The syntactic graph cannot otherwise predict changes in elaborator-generated realizations absent from final proof dependencies.
