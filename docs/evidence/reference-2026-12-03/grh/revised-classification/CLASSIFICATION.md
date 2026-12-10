# grh: reference classes (original PR B eligible population)

| Class | Original commands | Still present | Lines (original/live) | LeanLean tokens (original/live) |
|---|---:|---:|---:|---:|
| A | 136 | 125 | 1,309 / 1,183 | 19,504 / 17,491 |
| B | 27 | 27 | 62 / 62 | 990 / 990 |
| C | 252 | 252 | 1,932 / 1,932 | 28,369 / 28,369 |

A is the greatest removable fixpoint. B has only parser-authorized hint-list references in surviving commands. C includes non-hint/statement references, unresolved lexical homonyms, unrecognized syntax and observed generated-environment barriers. Counts include earlier PR B removals so the original populations remain 415 / 6,571. Live values alone are proposed now.

## Examples

### Class A

- `New.evalClassReps_apply` — src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean byte 5702; 4 lines, 50 tokens; no surviving references after fixpoint.
- `New.freeLevelEquiv_apply` — src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean byte 15004; 6 lines, 82 tokens; no surviving references after fixpoint.
- `New.highestVector_cyclic` — src/Lib/Adelic/AutomorphicForms/SmoothAlgebraicForms.lean byte 21225; 6 lines, 102 tokens; no surviving references after fixpoint.
- `New.Space.vecAtPoint_apply` — src/Lib/Adelic/Unitary/Defs.lean byte 25570; 1 lines, 25 tokens; no surviving references after fixpoint.
- `New.Space.card_eq_of_perp_subset` — src/Lib/Adelic/Witt/IwasawaDecomposition.lean byte 12950; 32 lines, 583 tokens; no surviving references after fixpoint.
- `New.Space.exists_splitting_of_perp_eq` — src/Lib/Adelic/Witt/IwasawaDecomposition.lean byte 15642; 35 lines, 610 tokens; no surviving references after fixpoint.
- `New.CMLattice.rescale_translatedY_mem_and_rescale_theta_eq` — src/Lib/CM/Integrality/IsogenyIntegrality.lean byte 7029; 6 lines, 71 tokens; no surviving references after fixpoint.
- `New.AlgHeckeChar.conjugateBy` — src/Lib/ClassField/HeckeCharacter/AlgebraicValues.lean byte 10610; 16 lines, 151 tokens; no surviving references after fixpoint.
- `New.AlgHeckeChar.conjugateBy_apply` — src/Lib/ClassField/HeckeCharacter/AlgebraicValues.lean byte 11641; 1 lines, 30 tokens; no surviving references after fixpoint.
- `New.AlgHeckeChar.conjugateBy_exponent` — src/Lib/ClassField/HeckeCharacter/AlgebraicValues.lean byte 12030; 3 lines, 42 tokens; no surviving references after fixpoint.

### Class B

- `New.val_ideleAt_principalIdele` — src/Lib/ClassField/Global/ExistenceTheorem.lean byte 3165; 3 lines, 43 tokens; hint:simp at src/Lib/ClassField/Global/ExistenceTheorem.lean:320 → New.IsPlaceOver.smul_root_eq_of_local_pow.
- `New.Variety.PerfectLine.pointOrTorus_true` — src/Lib/Cohomology/ProjectiveLine/PerfectLine.lean byte 4395; 1 lines, 12 tokens; hint:simp at src/Lib/Cohomology/ProjectiveLine/PerfectLine.lean:314 → New.Variety.PerfectLine.perfectRing_pointOrTorus.
- `New.Variety.PerfectLine.pointOrTorus_false` — src/Lib/Cohomology/ProjectiveLine/PerfectLine.lean byte 4469; 1 lines, 13 tokens; hint:simp at src/Lib/Cohomology/ProjectiveLine/PerfectLine.lean:313 → New.Variety.PerfectLine.perfectRing_pointOrTorus.
- `New.mul_toCol` — src/Lib/DiscreteSeries/Haar/GramCoordinates.lean byte 6288; 2 lines, 45 tokens; hint:simp at src/Lib/DiscreteSeries/Haar/GramCoordinates.lean:126 → New.mul_joinCol.
- `New.toCorner_symm_apply` — src/Lib/DiscreteSeries/Haar/GramCoordinates.lean byte 6773; 2 lines, 54 tokens; hint:simp at src/Lib/DiscreteSeries/Haar/GramCoordinates.lean:442 → New.exists_measurePreserving_hermCorner.
- `_private.Lib.GaloisRep.Pseudocharacter.Pseudorepresentations.0.New.newtonPoly_zero` — src/Lib/GaloisRep/Pseudocharacter/Pseudorepresentations.lean byte 27350; 1 lines, 22 tokens; hint:simp at src/Lib/GaloisRep/Pseudocharacter/Pseudorepresentations.lean:455 → New.eval_newtonPoly; hint:simp at src/Lib/GaloisRep/Pseudocharacter/Pseudorepresentations.lean:470 → New.eval_newtonPoly; hint:simp at src/Lib/GaloisRep/Pseudocharacter/Pseudorepresentations.lean:473 → New.eval_newtonPoly.
- `_private.Lib.PadicComparison.Descent.AlmostDescent.0.New.Variety.coeffMap_comp` — src/Lib/PadicComparison/Descent/AlmostDescent.lean byte 16129; 3 lines, 41 tokens; hint:simp at src/Lib/PadicComparison/Descent/AlmostDescent.lean:312 → New.Variety.tensorPush_comp.
- `_private.Lib.PadicHodge.PeriodRings.DeRhamPeriods.0.New.Period.frobEnd_eq_smul` — src/Lib/PadicHodge/PeriodRings/DeRhamPeriods.lean byte 7599; 3 lines, 31 tokens; hint:simp at src/Lib/PadicHodge/PeriodRings/DeRhamPeriods.lean:187 → New.Period.exists_tPeriod.
- `New.Period.tPeriod_def` — src/Lib/PadicHodge/PeriodRings/DeRhamPeriods.lean byte 12776; 1 lines, 11 tokens; hint:simp at src/Lib/PadicHodge/PeriodRings/DeRhamPeriods.lean:325 → New.Period.smul_tPeriod.
- `New.Space.apply_eq_rawTheta` — src/Lib/Weil/Construction/AdelicRepresentation.lean byte 57094; 1 lines, 14 tokens; hint:simp at src/Lib/Weil/Construction/AdelicRepresentation.lean:1012 → New.Space.rho_apply.

### Class C

- `New.evalAt_adeleOfLocal_of_notMem` — src/Lib/Adelic/Adeles/SemilocalProducts.lean byte 9209; 2 lines, 34 tokens; other:potential_generated_realization at src/Lib/Adelic/Adeles/SemilocalProducts.lean:187 → New.LocProd.
- `New.Space.toAlgForm_eq_toAlgFormFun` — src/Lib/Adelic/AutomorphicForms/AutomorphicAsAlgebraic.lean byte 14345; 4 lines, 58 tokens; other:potential_generated_realization at src/Lib/Adelic/AutomorphicForms/AutomorphicAsAlgebraic.lean:239 → New.Space.toAlgForm; other:potential_generated_realization at src/Lib/Adelic/AutomorphicForms/AutomorphicAsAlgebraic.lean:239 → New.Space.toAlgFormFun.
- `New.freeLevelEquiv_symm_apply` — src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean byte 15428; 7 lines, 88 tokens; other:potential_generated_realization at src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean:270 → New.deltaForm.
- `New.Rows.apply_eq_evalForm` — src/Lib/Adelic/AutomorphicForms/PAdicGauge.lean byte 28484; 1 lines, 18 tokens; hint:simp at src/New/OneLift/ComparisonOperator/GluingMaps.lean:380 → New.Rows.inner_adjoint_glue; hint:simp at src/New/OneLift/ComparisonOperator/GluingMaps.lean:782 → New.Rows.normSqAt_glue_le; hint:simp at src/New/OneLift/HeckeValues/AlgebraicPartIntegrality.lean:170 → New.Data.CriticalPair.trivialLift_apply.
- `New.card_classAut_mul_mul` — src/Lib/Adelic/Hecke/Basic.lean byte 6996; 9 lines, 195 tokens; hint:rw at src/Lib/Adelic/Hecke/Basic.lean:159 → New.classSum_eq_finsum_of_rep; other:potential_generated_realization at src/Lib/Adelic/Hecke/Basic.lean:137 → New.classAut.
- `New.classSum_eq_finsum_of_rep` — src/Lib/Adelic/Hecke/Basic.lean byte 7882; 10 lines, 211 tokens; other:potential_generated_realization at src/Lib/Adelic/Hecke/Basic.lean:154 → New.classAut.
- `New.TestFunction.eval_apply` — src/Lib/Adelic/TraceFormula/FibreIntegral.lean byte 3089; 1 lines, 22 tokens; hint:simp at src/Lib/Adelic/TraceFormula/FibreIntegral.lean:221 → New.TestFunction.sum_compactMean_conjugate_eq_zero; term_or_other at src/Lib/Adelic/TraceFormula/FibreIntegral.lean:222 → New.TestFunction.sum_compactMean_conjugate_eq_zero.
- `New.TestFunction.setIndicator_apply` — src/Lib/Adelic/TraceFormula/FibreIntegral.lean byte 5803; 2 lines, 39 tokens; hint:simp at src/Lib/Adelic/TraceFormula/FibreIntegral.lean:172 → New.TestFunction.exists_extension; other:potential_generated_realization at src/Lib/Adelic/TraceFormula/FibreIntegral.lean:118 → New.TestFunction.setIndicator.
- `New.coe_cutInclusion_meanAt_apply` — src/Lib/Adelic/TraceFormula/LevelCut.lean byte 14698; 3 lines, 62 tokens; term_or_other at src/Lib/Adelic/TraceFormula/LevelCut.lean:334 → New.lineRelation_offAction; other:potential_generated_realization at src/Lib/Adelic/TraceFormula/LevelCut.lean:254 → New.localRep; other:potential_generated_realization at src/Lib/Adelic/TraceFormula/LevelCut.lean:254 → New.meanAt.
- `New.asAlgebraHom_sphericalMeanElement` — src/Lib/Adelic/TraceFormula/LineStabiliser.lean byte 25443; 2 lines, 14 tokens; term_or_other at src/Lib/Adelic/TraceFormula/LevelCut.lean:232 → New.meanAt; other:potential_generated_realization at src/Lib/Adelic/TraceFormula/LineStabiliser.lean:449 → New.sphericalMean; other:potential_generated_realization at src/Lib/Adelic/TraceFormula/LineStabiliser.lean:449 → New.sphericalMeanElement.

## Historical PR B outcomes

| Class | Prior final outcome | Commands |
|---|---|---:|
| A | withdrawn at search bound; necessity unproved | 125 |
| A | accepted | 11 |
| B | withdrawn at search bound; necessity unproved | 27 |
| C | withdrawn at search bound; necessity unproved | 243 |
| C | failed diagnostic batch or command; see exact trial | 9 |

These are final historical ledger categories, not a claim that every member of a failed module/batch was individually necessary. The raw crosswalk is in `historical-outcomes.json.gz`. Contextual single-change generated `congr_simp` failures have SHA-bound passing controls and are retained as C. The syntactic graph cannot otherwise predict changes in elaborator-generated realizations absent from final proof dependencies.
