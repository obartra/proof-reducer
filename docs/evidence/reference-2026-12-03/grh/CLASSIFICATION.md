# grh: reference classes (original PR B eligible population)

| Class | Original commands | Still present | Lines (original/live) | LeanLean tokens (original/live) |
|---|---:|---:|---:|---:|
| A | 311 | 300 | 3,000 / 2,874 | 44,064 / 42,051 |
| B | 37 | 37 | 82 / 82 | 1,352 / 1,352 |
| C | 67 | 67 | 221 / 221 | 3,447 / 3,447 |

A is the greatest removable fixpoint. B has only parser-authorized hint-list references in surviving commands. C includes non-hint/statement references, unresolved lexical homonyms, unrecognized syntax and observed generated-environment barriers. Counts include earlier PR B removals so the original populations remain 415 / 6,571. Live values alone are proposed now.

## Examples

### Class A

- `New.evalAt_adeleOfLocal_of_notMem` — src/Lib/Adelic/Adeles/SemilocalProducts.lean byte 9209; 2 lines, 34 tokens; no surviving references after fixpoint.
- `New.Space.toAlgForm_eq_toAlgFormFun` — src/Lib/Adelic/AutomorphicForms/AutomorphicAsAlgebraic.lean byte 14345; 4 lines, 58 tokens; no surviving references after fixpoint.
- `New.evalClassReps_apply` — src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean byte 5702; 4 lines, 50 tokens; no surviving references after fixpoint.
- `New.freeLevelEquiv_apply` — src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean byte 15004; 6 lines, 82 tokens; no surviving references after fixpoint.
- `New.freeLevelEquiv_symm_apply` — src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean byte 15428; 7 lines, 88 tokens; no surviving references after fixpoint.
- `New.highestVector_cyclic` — src/Lib/Adelic/AutomorphicForms/SmoothAlgebraicForms.lean byte 21225; 6 lines, 102 tokens; no surviving references after fixpoint.
- `New.card_classAut_mul_mul` — src/Lib/Adelic/Hecke/Basic.lean byte 6996; 9 lines, 195 tokens; no surviving references after fixpoint.
- `New.classSum_eq_finsum_of_rep` — src/Lib/Adelic/Hecke/Basic.lean byte 7882; 10 lines, 211 tokens; no surviving references after fixpoint.
- `New.Space.vecAtPoint_apply` — src/Lib/Adelic/Unitary/Defs.lean byte 25570; 1 lines, 25 tokens; no surviving references after fixpoint.
- `New.Space.card_eq_of_perp_subset` — src/Lib/Adelic/Witt/IwasawaDecomposition.lean byte 12950; 32 lines, 583 tokens; no surviving references after fixpoint.

### Class B

- `New.TestFunction.setIndicator_apply` — src/Lib/Adelic/TraceFormula/FibreIntegral.lean byte 5803; 2 lines, 39 tokens; hint:simp at src/Lib/Adelic/TraceFormula/FibreIntegral.lean:172 → New.TestFunction.exists_extension.
- `New.offPlace_apply` — src/Lib/Adelic/TraceFormula/OffPlace.lean byte 2364; 2 lines, 33 tokens; hint:simp at src/Lib/Adelic/TraceFormula/LevelCut.lean:81 → New.apply_eq_offRep_localRep; hint:simp at src/Lib/Adelic/TraceFormula/OffPlace.lean:56 → New.atPlace_offPlace; hint:simp at src/Lib/Adelic/TraceFormula/OffPlace.lean:86 → New.convIndicator_mapDomain_offPlace.
- `New.Space.geometricSide_apply` — src/Lib/Adelic/TraceFormula/ReduciblePolynomials.lean byte 7806; 3 lines, 71 tokens; hint:simp at src/Lib/Adelic/TraceFormula/OrbitalUnfolding.lean:353 → New.Space.volume_mul_trace_eq; hint:simp at src/Lib/Adelic/TraceFormula/ReduciblePolynomials.lean:146 → New.Space.geometricSide_coe_finset; hint:simp at src/Lib/Adelic/TraceFormula/ReduciblePolynomials.lean:200 → New.Space.geometricSide_translate.
- `_private.Lib.ClassField.Global.CMSplittingCharacters.0.New.idOrConjInv_false` — src/Lib/ClassField/Global/CMSplittingCharacters.lean byte 46796; 1 lines, 16 tokens; hint:simp at src/Lib/ClassField/Global/CMSplittingCharacters.lean:860 → New.IsFromU1.apply_idOrConjInv.
- `New.val_ideleAt_principalIdele` — src/Lib/ClassField/Global/ExistenceTheorem.lean byte 3165; 3 lines, 43 tokens; hint:simp at src/Lib/ClassField/Global/ExistenceTheorem.lean:320 → New.IsPlaceOver.smul_root_eq_of_local_pow.
- `_private.Lib.ClassField.Grunwald.0.New.QZChar.symmetrise_val_apply` — src/Lib/ClassField/Grunwald.lean byte 17984; 2 lines, 31 tokens; hint:simp at src/Lib/ClassField/Grunwald.lean:293 → New.QZChar.abelianLift_symmetrise.
- `New.Variety.PerfectLine.pointOrTorus_true` — src/Lib/Cohomology/ProjectiveLine/PerfectLine.lean byte 4395; 1 lines, 12 tokens; hint:simp at src/Lib/Cohomology/ProjectiveLine/PerfectLine.lean:314 → New.Variety.PerfectLine.perfectRing_pointOrTorus.
- `New.Variety.PerfectLine.pointOrTorus_false` — src/Lib/Cohomology/ProjectiveLine/PerfectLine.lean byte 4469; 1 lines, 13 tokens; hint:simp at src/Lib/Cohomology/ProjectiveLine/PerfectLine.lean:313 → New.Variety.PerfectLine.perfectRing_pointOrTorus.
- `New.mul_toCol` — src/Lib/DiscreteSeries/Haar/GramCoordinates.lean byte 6288; 2 lines, 45 tokens; hint:simp at src/Lib/DiscreteSeries/Haar/GramCoordinates.lean:126 → New.mul_joinCol.
- `New.toCorner_symm_apply` — src/Lib/DiscreteSeries/Haar/GramCoordinates.lean byte 6773; 2 lines, 54 tokens; hint:simp at src/Lib/DiscreteSeries/Haar/GramCoordinates.lean:442 → New.exists_measurePreserving_hermCorner.

### Class C

- `New.Rows.apply_eq_evalForm` — src/Lib/Adelic/AutomorphicForms/PAdicGauge.lean byte 28484; 1 lines, 18 tokens; hint:simp at src/New/OneLift/ComparisonOperator/GluingMaps.lean:380 → New.Rows.inner_adjoint_glue; hint:simp at src/New/OneLift/ComparisonOperator/GluingMaps.lean:782 → New.Rows.normSqAt_glue_le; hint:simp at src/New/OneLift/HeckeValues/AlgebraicPartIntegrality.lean:170 → New.Data.CriticalPair.trivialLift_apply.
- `New.TestFunction.eval_apply` — src/Lib/Adelic/TraceFormula/FibreIntegral.lean byte 3089; 1 lines, 22 tokens; hint:simp at src/Lib/Adelic/TraceFormula/FibreIntegral.lean:221 → New.TestFunction.sum_compactMean_conjugate_eq_zero; term_or_other at src/Lib/Adelic/TraceFormula/FibreIntegral.lean:222 → New.TestFunction.sum_compactMean_conjugate_eq_zero.
- `New.coe_cutInclusion_meanAt_apply` — src/Lib/Adelic/TraceFormula/LevelCut.lean byte 14698; 3 lines, 62 tokens; term_or_other at src/Lib/Adelic/TraceFormula/LevelCut.lean:334 → New.lineRelation_offAction.
- `New.asAlgebraHom_sphericalMeanElement` — src/Lib/Adelic/TraceFormula/LineStabiliser.lean byte 25443; 2 lines, 14 tokens; term_or_other at src/Lib/Adelic/TraceFormula/LevelCut.lean:232 → New.meanAt.
- `New.constantCoeff_seriesToCp` — src/Lib/CM/FormalGroup/IntegralParameter.lean byte 3534; 2 lines, 29 tokens; term_or_other at src/Lib/CM/FormalGroup/FormalParameter.lean:201 → New.CMLattice.exists_rescale_piPrime_formalParam_eq; term_or_other at src/Lib/CM/FormalGroup/FormalParameter.lean:264 → New.CMLattice.exists_scaled_formalParam; term_or_other at src/Lib/CM/FormalGroup/IntegralParameter.lean:119 → New.subst_seriesToCp_subst.
- `_private.Lib.Cohomology.Etale.Basic.0.New.Variety.reprBy_map_down` — src/Lib/Cohomology/Etale/Basic.lean byte 21758; 3 lines, 42 tokens; term_or_other at src/Lib/Cohomology/Etale/Basic.lean:442 → New.Variety.baseRingMap_map.
- `New.Variety.witnessed.universalClass_zero` — src/Lib/Cohomology/Etale/BijectiveComparisons.lean byte 10466; 2 lines, 14 tokens; term_or_other at src/Lib/Cohomology/Etale/BijectiveComparisons.lean:272 → New.Variety.witnessed.map_cocycleClass; term_or_other at src/Lib/Cohomology/Hodge/GrothendieckSymbol.lean:494 → New.Variety.symbolClass_one.
- `New.Variety.witnessed.universalClass_succ` — src/Lib/Cohomology/Etale/BijectiveComparisons.lean byte 10545; 4 lines, 26 tokens; term_or_other at src/Lib/Cohomology/Etale/BijectiveComparisons.lean:284 → New.Variety.witnessed.map_cocycleClass; term_or_other at src/Lib/Cohomology/Hodge/GrothendieckSymbol.lean:494 → New.Variety.symbolClass_one.
- `New.Variety.witnessed.cocycleClass_apply` — src/Lib/Cohomology/Etale/BijectiveComparisons.lean byte 11119; 3 lines, 33 tokens; term_or_other at src/Lib/Cohomology/Etale/BijectiveComparisons.lean:289 → New.Variety.witnessed.map_cocycleClass; term_or_other at src/Lib/Cohomology/Hodge/GrothendieckSymbol.lean:494 → New.Variety.symbolClass_one.
- `_private.Lib.Cohomology.Etale.DenseSubfunctors.0.New.Variety.H.mapHom_apply` — src/Lib/Cohomology/Etale/DenseSubfunctors.lean byte 13775; 2 lines, 31 tokens; term_or_other at src/Lib/Cohomology/Etale/DenseSubfunctors.lean:274 → New.Variety.H.sum_map_eq_zero_of_relationLocus.

## Historical PR B outcomes

| Class | Prior final outcome | Commands |
|---|---|---:|
| A | withdrawn at search bound; necessity unproved | 298 |
| A | accepted | 11 |
| A | failed diagnostic batch or command; see exact trial | 2 |
| B | withdrawn at search bound; necessity unproved | 37 |
| C | withdrawn at search bound; necessity unproved | 60 |
| C | failed diagnostic batch or command; see exact trial | 7 |

These are final historical ledger categories, not a claim that every member of a failed module/batch was individually necessary. The raw crosswalk is in `historical-outcomes.json.gz`. Contextual single-change generated `congr_simp` failures have SHA-bound passing controls and are retained as C. The syntactic graph cannot otherwise predict changes in elaborator-generated realizations absent from final proof dependencies.
