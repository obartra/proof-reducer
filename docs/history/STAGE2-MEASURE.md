# Stage 2 S1: measurement

Measured 2026-12-05. No transforms were applied, no project rebuilds ran, and both current results remained unchanged. This branch stacks on PR #12 (`3e7014389b85db2a355197c3f8445b85364ba02f`); PRs #6–#12 were open when the work started. No merge or paid service was used.


| Current closure | Modules | Lines¹ | LeanLean tokens¹ | Compiled records | Mapped source commands | Types normalized | Type cap exclusions |
|---|---|---|---|---|---|---|---|
| GRH | 803 | 298,537 | 4,492,258 | 64,528 | 22,332 | 20,822 | 1,510 |
| Nonvanishing | 2924 | 338,757 | 4,268,818 | 44,402 | 20,236 | 19,985 | 251 |


¹ Closure totals are the published Stage 1 measurements, rebound here to unchanged artifacts. Source anchors are authored `lemma`, `theorem`, `def`, `abbrev`, `opaque`, `instance`, plus explicit alias outputs; duplicate and single-use categories use source lemmas/theorems only. Root-package scope excludes dependency-package declarations. GRH has 486 and Nonvanishing 92 authored anchors with unsupported non-plain command prefixes; these are excluded from the mapped universe. Three alias outputs in two GRH source commands are included and their token budgets counted atomically. No mapped anchor lacked compiled data.

## Results and savings definitions

All token metrics use the repository LeanLean lexer. A proof body starts at the command assignment, excludes the leading `by`, and includes tactic arguments and proof-local declarations. Default binders and `let` assignments in a statement are not proof boundaries. These are source-size measurements, not compiled proof-term sizes.


| Metric | GRH | Nonvanishing |
|---|---|---|
| Duplicate clusters | 7 | 67 |
| Source lemmas in duplicate clusters | 14 | 153 |
| Duplicate proof-token gross saving: keep absolute shortest | 415 | 4,328 |
| Clusters with usable existing-import host | 7 | 58 |
| Absolute shortest depends on another cluster member | 2 | 1 |
| Independent keeper + existing-import alias estimate | 61 | 3,247 |
| Thin wrapper declaration outputs | 97 | 164 |
| Wrapper whole-command gross token budget | 4,785 | 5,599 |
| Identical, plain wrapper first-pass candidates | 2 | 50 |
| Their whole-command gross token budget | 52 | 338 |
| Strict single-use source lemmas | 7,242 | 8,799 |
| Folding header-token budget | 738,601 | 1,249,116 |


Duplicate gross saving is `sum(proof tokens) − min(proof tokens)` per cluster. It assumes every remaining name can use the keeper. The usable estimate instead chooses the shortest member with no transitive dependency on another member, requires an existing-import host, and budgets one token for each replacement reference. Arguments, insertion order, implicit inference and elaboration are untested; that estimate is optimistic. Declarations and attributes remain in this alias estimate.

Wrapper budgets count the entire removable source command, once per atomic range. They exclude rewriting uses, required arguments, registration changes and qualification costs. Identical statements do not prove equality of arbitrary definitions: the first-pass subset requires a theorem or an identity eta/direct alias, no decoration, no compound command, and no unmapped compiled users. Even this subset requires a future build and gate.

Single-use folding budgets count `command tokens − proof tokens`: the header that could disappear if the proof moves once. They do not predict the net change after capture avoidance, argument substitution, local `have`/`let` syntax, or removal of the old application. A header budget is neither a certified net saving nor a promise that the proof can be folded unchanged.

## Duplicate statements

The reader deserializes exported/server/private compiled module parts directly. It applies the byte-exact vendored `Normalize.lean` to closed declaration types. Equality is alpha-canonical syntax, with binder information and universe renaming preserved; no beta reduction or definition unfolding is performed. The vendored 100,000-expanded-node / 1,024-depth limits are unchanged. All 1,510 GRH and 251 Nonvanishing normalization failures hit the node limit and are explicitly excluded from duplicate discovery; consequently these counts are a lower bound over the full closure.

An existing-import host must be a root module already in the transitive import closure of every source/compiled user and every member module (the module itself is allowed). The retained proof’s type/body dependencies must already be available there, ignoring its own generated family. This introduces no new import edge and therefore no new import cycle. It does not certify source ordering. Every cluster ledger includes all members, modules, proof sizes, users, possible hosts, selected host and unknown dependencies. Nine Nonvanishing clusters lack a usable host under this test.

Examples follow, ranked by gross proof saving. GRH has seven clusters, so all seven are shown rather than inventing ten. Nonvanishing shows ten; the evidence contains all 67.

### GRH duplicate examples


| Cluster | Members / modules (proof tokens) | Existing-import host | Gross saving | Alias estimate | Shortest dependent |
|---|---|---|---|---|---|
| 0 | `LFunction_ne_zero_of_half_lt_re` in `Main` (1)<br>`New.grh` in `New.Reduction.OneSidedBound` (290) | `New.Reduction.OneSidedBound` | 290 | 0 | yes |
| 5 | `New.LineBundle.IsHomogeneousCoords.mul` in `Lib.General.Geometry.ProjectiveSpace` (3)<br>`New.LineBundle.isHomogeneousCoords_mul_prod` in `Lib.General.Geometry.ProjectiveSpace` (61) | `Lib.General.Geometry.ProjectiveSpace` | 61 | 2 | yes |
| 4 | `New.Data.targetParameter_sub_one_add` in `New.UpperBound.Objects.Parameters` (6)<br>`New.Data.targetParameter_k_sub_one_add` in `New.UpperBound.Objects.Weights` (35) | `New.Reduction.Data.LevelAndTwists` | 35 | 34 | no |
| 2 | `New.RealPlace.realFrameGram_eq` in `New.Spanning.RemainingTerms.OneRealPlace` (13)<br>`New.RealPlace.realFrameGram_eq_conjTranspose_mul` in `New.Spanning.Bessel.GramSection` (14) | `New.Spanning.Bessel.Basic` | 14 | 13 | no |
| 6 | `_private.Lib.Cyclotomic.Kolyvagin.ReciprocityComponentBounds.0.New.OddPart.ne_zero_of_coprime` in `Lib.Cyclotomic.Kolyvagin.ReciprocityComponentBounds` (12)<br>`New.Parameters.ne_zero_of_prime_coprime` in `New.Derivatives.Vacuum.StandardDataProducts` (13) | `Lib.ClassField.Global.Chebotarev` | 13 | 12 | no |
| 1 | `New.CMLattice.mem_valRingCp_iff_norm_le_one` in `Lib.CM.Integrality.TorsionValues` (1)<br>`New.mem_valRingCp` in `Lib.General.Algebra.AdicCompletion` (1) | `Lib.General.Algebra.AdicCompletion` | 1 | 0 | no |
| 3 | `New.WeilData.upsilonU1_apply` in `Lib.Weil.DualPair.Defs` (1)<br>`_private.Lib.Weil.DualPair.MixedModel.0.New.Space.Splitting.upsilonU1_apply` in `Lib.Weil.DualPair.MixedModel` (1) | `Lib.Weil.DualPair.Defs` | 1 | 0 | no |


### Nonvanishing duplicate examples


| Cluster | Members / modules (proof tokens) | Existing-import host | Gross saving | Alias estimate | Shortest dependent |
|---|---|---|---|---|---|
| 59 | `OAI.SevenEighths.HeckeDyadic.profile_strip_decay` in `OAI.NumberTheory.DirichletL.Hecke.DyadicJoins` (7)<br>`OAI.CubicReflectionKernel.mellin_strip_source_bound` in `OAI.NumberTheory.DirichletL.Mellin.UniformKernelBounds` (426) | `OAI.NumberTheory.DirichletL.Mellin.UniformKernelBounds` | 426 | 6 | yes |
| 49 | `OAI.CubicEisenstein.integral_radial_sq` in `OAI.NumberTheory.DirichletL.Eisenstein.HyperbolicSpace` (160)<br>`OAI.EisensteinSchwartzPoisson.complex_radial_norm_sq_integral` in `OAI.NumberTheory.DirichletL.GaussSum.ReflectionBrackets` (350) | `OAI.NumberTheory.DirichletL.GaussSum.ReflectionBrackets` | 350 | 349 | no |
| 29 | `OAI.DescentWeightedCauchy.weighted_cauchy_sq` in `OAI.NumberTheory.DirichletL.Mellin.ReflectedKernel` (149)<br>`OAI.AnalyticBridge.weighted_cauchy_sq` in `OAI.NumberTheory.DirichletL.Mellin.ExponentialSmoothing` (282) | `OAI.NumberTheory.DirichletL.Mellin.ExponentialSmoothing` | 282 | 281 | no |
| 23 | `OAI.SevenEighths.ProbeHighRowFamily.nonfloorPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.NonfloorClass` (22)<br>`_private.OAI.NumberTheory.DirichletL.Detector.CentralClassArithmetic.0.OAI.SevenEighths.ProbeHighRowFamily.classPoolOutside` in `OAI.NumberTheory.DirichletL.Detector.CentralClassArithmetic` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.CubeFixedPrimes.0.OAI.SevenEighths.ProbeHighRowFamily.fixedPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.CubeFixedPrimes` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorArithmetic.0.OAI.SevenEighths.ProbeHighRowFamily.floorPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorArithmetic` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorCollected.0.OAI.SevenEighths.ProbeHighRowFamily.collectedFloorPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorCollected` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorGlobal.0.OAI.SevenEighths.ProbeHighRowFamily.globalFloorPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorGlobal` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorGlobalIntegral.0.OAI.SevenEighths.ProbeHighRowFamily.globalFloorIntegralPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorGlobalIntegral` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorNormalized.0.OAI.SevenEighths.ProbeHighRowFamily.normalizedFloorPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorNormalized` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorSaving.0.OAI.SevenEighths.ProbeHighRowFamily.savingFloorPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.CubeFloorSaving` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.CubePrimeBound.0.OAI.SevenEighths.ProbeHighRowFamily.poolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.CubePrimeBound` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.NonfloorTransport.0.OAI.SevenEighths.ProbeHighRowFamily.nonfloorTransportPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.NonfloorTransport` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.NormalizedTransport.0.OAI.SevenEighths.ProbeHighRowFamily.transportPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.NormalizedTransport` (22)<br>`_private.OAI.NumberTheory.DirichletL.PrimeRows.NormalizedTransportSaving.0.OAI.SevenEighths.ProbeHighRowFamily.transportSavingPoolOutside` in `OAI.NumberTheory.DirichletL.PrimeRows.NormalizedTransportSaving` (22) | `OAI.NumberTheory.DirichletL.PrimeRows.CanonicalRayCube` | 264 | 252 | no |
| 25 | `_private.OAI.NumberTheory.DirichletL.Moments.SourceInputFirstSectorTailAggregate.0.OAI.SevenEighths.CenteredMomentSourceInputFirstSectorTail.pair_mass` in `OAI.NumberTheory.DirichletL.Moments.SourceInputFirstSectorTailAggregate` (258)<br>`_private.OAI.NumberTheory.DirichletL.Moments.SupportedTailAggregate.0.OAI.SevenEighths.CenteredMomentSupportedTailAggregate.pair_mass` in `OAI.NumberTheory.DirichletL.Moments.SupportedTailAggregate` (258) | `OAI.NumberTheory.DirichletL.Moments.FirstTailAggregate` | 258 | 257 | no |
| 63 | `_private.OAI.NumberTheory.DirichletL.Moments.FirstChildBound.0.OAI.SevenEighths.CenteredMomentFirstChildBound.weighted_norm_sum` in `OAI.NumberTheory.DirichletL.Moments.FirstChildBound` (83)<br>`_private.OAI.NumberTheory.DirichletL.Moments.SecondDescent.0.OAI.SevenEighths.CenteredMomentSecondDescent.weighted_norm_sum` in `OAI.NumberTheory.DirichletL.Moments.SecondDescent` (83)<br>`_private.OAI.NumberTheory.DirichletL.Moments.SecondExceptionalKernel.0.OAI.SevenEighths.CenteredMomentSecondExceptionalKernel.weighted_norm_sum` in `OAI.NumberTheory.DirichletL.Moments.SecondExceptionalKernel` (83) | `OAI.NumberTheory.DirichletL.Moments.ChildAssembly` | 166 | 164 | no |
| 53 | `OAI.SevenEighths.CenteredMomentEligibleEnergy.sqrt_sum_le` in `OAI.NumberTheory.DirichletL.Moments.EligibleEnergy` (91)<br>`OAI.SevenEighths.CenteredMomentFirstWindowBudgets.sqrt_sum_le` in `OAI.NumberTheory.DirichletL.Moments.FirstWindowBudgets` (157) | `OAI.NumberTheory.DirichletL.Moments.EligibleEnergy` | 157 | 156 | no |
| 51 | `OAI.SevenEighths.CenteredMomentFixedRay.supported_rayMask` in `OAI.NumberTheory.DirichletL.Moments.FixedRay` (16)<br>`OAI.SevenEighths.ProbePhysical.rayMask_supported` in `OAI.NumberTheory.DirichletL.Detector.SpectralCoefficient` (141) | none | 141 | 0 | no |
| 17 | `OAI.GeneralPrimitiveTrace.in_coordinate_lattice_of_two_phases` in `OAI.NumberTheory.DirichletL.PrimeRows.IdealGenerators` (131)<br>`_private.OAI.NumberTheory.DirichletL.Arithmetic.EisensteinEmbedding.0.OAI.PrimitiveTrace.in_coordinate_lattice_of_two_phases` in `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinEmbedding` (131) | none | 131 | 0 | no |
| 9 | `OAI.SevenEighths.ProbePhase.G_one` in `OAI.NumberTheory.DirichletL.Detector.PhasePowers` (55)<br>`OAI.SevenEighths.ProbePhysical.G_one` in `OAI.NumberTheory.DirichletL.Detector.IdealUnit` (112) | `OAI.NumberTheory.DirichletL.Detector.PhasePowers` | 112 | 111 | no |


## Thin wrappers

Detection combines source syntax, `.ilean` name resolution and the compiled body spine. Accepted forms are direct references/applications, `exact` applications, `simpa using`, eta expressions and explicit aliases. Application arguments are variables, constants or literals; complex argument expressions are excluded. Constructor/recursor heads are excluded (two GRH cases). `identical` means normalized type equality; `specialization` means a non-identical type with a compiled direct application/eta spine to the target; `other` includes `simpa` and alias/projection adapters; `unresolved` means the target type could not be normalized/resolved. The one unresolved Nonvanishing wrapper targets a root declaration excluded by the type-size cap. The detector is conservative: multi-step tactics and complex applications can conceal additional wrappers.


| Statement class | GRH | Nonvanishing |
|---|---|---|
| identical | 2 | 65 |
| specialization | 34 | 77 |
| other | 61 | 21 |
| unresolved | 0 | 1 |



| Source form | GRH | Nonvanishing |
|---|---|---|
| direct_application | 32 | 72 |
| direct_reference | 3 | 69 |
| eta | 3 | 0 |
| exact_application | 0 | 8 |
| explicit_alias | 3 | 0 |
| simpa_using | 56 | 15 |


Use counts below are exact recorded source-reference occurrences, not just distinct referrers. Full ledgers also contain collapsed compiled-user counts. Multi-output aliases are one atomic command; table budgets for their outputs are not additive. Ten examples per project include each available equality class, then the largest remaining command budgets.

### GRH wrapper examples


| Wrapper / module: line | Target | Form / statement class | Source uses | Command-token budget |
|---|---|---|---|---|
| `New.LineBundle.IsHomogeneousCoords.mul`<br>`Lib.General.Geometry.ProjectiveSpace`:310 | `New.LineBundle.isHomogeneousCoords_mul_prod` | direct_application / identical | 2 | 46 |
| `New.Lift.baseChangePairing_map`<br>`Lib.PadicHodge.Crystalline.Basic`:369 | `New.Lift.baseChangePairing_map_of_map_mul` | direct_application / specialization | 5 | 173 |
| `New.Filling.norm_div_massRatio_le`<br>`New.Spanning.MainTerm.FiniteSieveSystem`:87 | `ENNReal.toReal_mono` | simpa_using / other | 2 | 153 |
| `New.Variety.map_pointClass_eq_zero_of_injective`<br>`Lib.Cohomology.PointClass.LinearIndependence`:477 | `New.Variety.map_pointClass_eq_sum_of_injective` | simpa_using / other | 1 | 146 |
| `New.Selmer.normalizingAvatar_eq_of_isFrob`<br>`New.Congruences.FirstOrder.HeckeStrings`:265 | `New.Selmer.normalizingAvatar_eq_of_isFrob_inv` | simpa_using / other | 2 | 130 |
| `New.Seesaw.theta_tripleWeil_rat_mul`<br>`Lib.Weil.DualPair.TwoEdges`:300 | `New.Seesaw.theta_tripleWeil_mul_mul_eq_of_mem_Gamma` | eta / specialization | 2 | 123 |
| `New.Heisenberg.IsVacuum.form_eq_mul_modelInner`<br>`Lib.Weil.Construction.HeisenbergModel`:725 | `New.Heisenberg.IsVacuum.integral_form_eq_mul_modelInner` | simpa_using / other | 0 | 118 |
| `New.Variety.map_pointClass_eq_sum`<br>`Lib.Cohomology.PointClass.LinearIndependence`:357 | `New.Variety.map_pointClass_eq_sum_of_isCoincidenceSet` | direct_application / specialization | 2 | 110 |
| `New.GaloisRep.IsTraceLimit.eventually_norm_trace_sub_le`<br>`Lib.PadicHodge.Limit.TraceLimit`:527 | `New.GaloisRep.eventually_trace_sub_sum_mem_closedBall` | simpa_using / other | 2 | 109 |
| `New.classIntegral_map_mul_right`<br>`Lib.Adelic.Hecke.ClassSums`:429 | `New.classIntegral_sum` | simpa_using / other | 8 | 96 |


### Nonvanishing wrapper examples


| Wrapper / module: line | Target | Form / statement class | Source uses | Command-token budget |
|---|---|---|---|---|
| `OAI.SevenEighths.HeckeDyadic.profile_strip_decay`<br>`OAI.NumberTheory.DirichletL.Hecke.DyadicJoins`:35 | `OAI.CubicReflectionKernel.mellin_strip_source_bound` | direct_application / identical | 1 | 124 |
| `OAI.SevenEighths.DetectorDictionaryInverseMarkedPadding.selectedSource_energy`<br>`OAI.NumberTheory.DirichletL.Dictionary.InverseMarkedPadding`:110 | `OAI.SevenEighths.DetectorDictionaryInverseRawFiberSource.fiber_physical_energy_initial` | direct_application / specialization | 0 | 186 |
| `OAI.SevenEighths.ProbeRadialMellin.radial_mellin_one_sixth_pos`<br>`OAI.NumberTheory.DirichletL.Detector.RadialMellin`:380 | `OAI.SevenEighths.ProbeRadialMellin.radial_mellin_positive` | simpa_using / other | 1 | 125 |
| `OAI.SevenEighths.InverseReflectedPhase.originalSplitControlled_physical`<br>`OAI.NumberTheory.DirichletL.Reflection.OriginalChoicePhysical`:45 | `OAI.SevenEighths.InverseReflectedPhase.originalSplitControlled_value` | exact_application / unresolved | 1 | 254 |
| `OAI.CubicEisenstein.cubeSourceDifference_decay`<br>`OAI.NumberTheory.DirichletL.Eisenstein.CubeEigenrelation`:155 | `OAI.CubicEisenstein.cubeSource_difference_decay_from_representatives` | direct_application / specialization | 1 | 185 |
| `OAI.SevenEighths.DetectorDictionaryInverseMarkedPadding.selectedSource_norm`<br>`OAI.NumberTheory.DirichletL.Dictionary.InverseMarkedPadding`:90 | `OAI.SevenEighths.DetectorDictionaryInverseRawFiberSource.fiber_physical_norm_initial` | direct_application / specialization | 1 | 184 |
| `OAI.QuadraticGaussRay.canonicalProductG_eq_fixed_quotient`<br>`OAI.NumberTheory.DirichletL.GaussSum.SquarePhaseFactorization`:544 | `OAI.QuadraticGaussRay.canonicalProductG_eq_fixedGValue` | direct_application / specialization | 1 | 146 |
| `OAI.SevenEighths.CenteredMomentFirstMixedAllowance.actual_allowance_sum`<br>`OAI.NumberTheory.DirichletL.Moments.FirstMixedAllowance`:28 | `OAI.SevenEighths.CenteredMomentFirstCanonicalAllowance.actual_canonical_common_support_allowance` | direct_application / specialization | 1 | 145 |
| `OAI.SevenEighths.CenteredMomentEnergyChildState.actualState_width`<br>`OAI.NumberTheory.DirichletL.Energy.ChildState`:98 | `OAI.SevenEighths.CenteredMomentSecondChildRadialWidth.dyadic_log_budget` | exact_application / specialization | 0 | 143 |
| `OAI.ProbeGramJointConstruction.jointProfile_factorization`<br>`OAI.NumberTheory.DirichletL.Detector.GramJointConstruction`:225 | `OAI.ProbeGramJointConstruction.rawProfile_eq_patchedProfile` | direct_application / specialization | 1 | 139 |


## Single-use helpers

A strict single-use lemma has exactly one `.ilean` usage outside its own generated family, that usage belongs to a mapped surviving source command, and its complete compiled source-user set is exactly that same command. Generated families are collapsed to their source owner; unknown compiled users disqualify it. This excludes helpers used once explicitly but also implicitly by another compiled proof. “Once” means one recorded occurrence, not merely one user. Rebuild fan-out is the use-site module plus all current root modules transitively importing it; dependency-package modules are excluded. Every helper’s unique referrer, use-site module, source declaration line and fan-out are in the full ledger.


| Use-site rebuild fan-out | GRH | Nonvanishing |
|---|---|---|
| min | 1 | 1 |
| median | 27.0 | 570 |
| max | 713 | 2856 |


The following ten examples per project maximize header budgets among undecorated body-use helpers with fan-out at most ten. A line identifies the declaration, not the exact reference token.

### GRH single-use examples


| Helper / module: line | Unique user / module: line | Header-token budget | Rebuild fan-out |
|---|---|---|---|
| `New.Selmer.exists_isCommonRibetElement_addVal_le`<br>`New.Congruences.FirstOrder.RibetLemma`:522 | `New.Selmer.ribet_columns`<br>`New.Congruences.FirstOrder.RibetElement`:268 | 774 | 8 |
| `New.Selmer.ribet_columns`<br>`New.Congruences.FirstOrder.RibetElement`:268 | `New.Selmer.exists_isCommonRibetElement_ellVal_le`<br>`New.Congruences.FirstOrder.DenominatorBound`:464 | 641 | 7 |
| `New.Patching.BaseLevel.exists_diagOp_mem_ellIntegralForms`<br>`New.Congruences.FirstOrder.AuxiliaryPrimeTie`:626 | `New.Selmer.exists_ellVal_le_and_diagOp_mem_ellIntegralForms`<br>`New.Congruences.FirstOrder.DenominatorBound`:519 | 603 | 7 |
| `New.Selmer.exists_isCommonRibetElement_ellVal_le`<br>`New.Congruences.FirstOrder.DenominatorBound`:464 | `New.Selmer.exists_ellVal_le_and_diagOp_mem_ellIntegralForms`<br>`New.Congruences.FirstOrder.DenominatorBound`:519 | 577 | 7 |
| `New.Selmer.exists_taylorWilesPlaces_hasRootChain`<br>`New.Congruences.FirstOrder.DenominatorBound`:279 | `New.Selmer.exists_ellVal_le_and_diagOp_mem_ellIntegralForms`<br>`New.Congruences.FirstOrder.DenominatorBound`:519 | 554 | 7 |
| `New.Selmer.exists_ellVal_le_and_diagOp_mem_ellIntegralForms`<br>`New.Congruences.FirstOrder.DenominatorBound`:519 | `New.Selmer.exists_linearMap_eq_smul_mem_integralForms`<br>`New.Congruences.FirstOrder.DenominatorBound`:1021 | 553 | 7 |
| `New.Seesaw.integral_theta_tripleWeil_eq_lift_comp`<br>`New.UpperBound.Seesaw.UnfoldingStages`:116 | `New.Data.exists_unfoldStage_eq_algFormCoeff_of_sourceFn`<br>`New.UpperBound.Seesaw.UnfoldingStages`:748 | 549 | 8 |
| `New.Data.columnPeriod_eq_mul_rowPeriod`<br>`New.Determinant.AuxiliaryForms.DiagonalTurns`:526 | `New.Data.exists_transfersPeriods_diagonal`<br>`New.Determinant.AuxiliaryForms.DiagonalTurns`:586 | 538 | 7 |
| `New.Selmer.exists_traceIdeal_multiplier_eq_sum_det`<br>`New.Congruences.FirstOrder.RibetLemma`:201 | `New.Selmer.exists_isCommonRibetElement_addVal_le`<br>`New.Congruences.FirstOrder.RibetLemma`:522 | 532 | 9 |
| `New.Rows.stdClassSum_period_eq_zero`<br>`New.OneLift.FalseLifts.PeriodsOfFalseLifts`:601 | `New.Data.isTestForm_trivialLiftClassSum_pointForm`<br>`New.OneLift.HeckeValues.TwistedValueHeights`:436 | 528 | 7 |


### Nonvanishing single-use examples


| Helper / module: line | Unique user / module: line | Header-token budget | Rebuild fan-out |
|---|---|---|---|
| `OAI.SevenEighths.ProbeFinalAssembly.actual_high_probe_from_raw_moments`<br>`OAI.NumberTheory.DirichletL.Detector.FinalAssemblyHigh`:19 | `OAI.SevenEighths.ProbeFinalAssembly.fixed_high_bound`<br>`OAI.NumberTheory.DirichletL.Detector.FinalAssemblyFixedHigh`:14 | 1,981 | 6 |
| `OAI.SevenEighths.ProbeHighRowFamily.actual_nonfloor_rows_saving`<br>`OAI.NumberTheory.DirichletL.PrimeRows.NonfloorCollected`:16 | `OAI.SevenEighths.ProbeHighRowFamily.actual_high_probe_from_raw_moments`<br>`OAI.NumberTheory.DirichletL.PrimeRows.HighFromMoments`:18 | 1,609 | 8 |
| `OAI.SevenEighths.ProbeFinalAssembly.actual_nonfloor_rows_saving`<br>`OAI.NumberTheory.DirichletL.Detector.FinalAssemblyCollected`:18 | `OAI.SevenEighths.ProbeFinalAssembly.actual_high_probe_from_raw_moments`<br>`OAI.NumberTheory.DirichletL.Detector.FinalAssemblyHigh`:19 | 1,589 | 7 |
| `OAI.SevenEighths.ProbeHighRowFamily.actual_normalized_nonfloor_cube`<br>`OAI.NumberTheory.DirichletL.PrimeRows.NonfloorNormalized`:17 | `OAI.SevenEighths.ProbeHighRowFamily.actual_nonfloor_rows_saving`<br>`OAI.NumberTheory.DirichletL.PrimeRows.NonfloorCollected`:16 | 1,485 | 10 |
| `OAI.SevenEighths.ProbeFinalAssembly.actual_normalized_nonfloor_cube`<br>`OAI.NumberTheory.DirichletL.Detector.FinalAssemblyNormalized`:18 | `OAI.SevenEighths.ProbeFinalAssembly.actual_nonfloor_rows_saving`<br>`OAI.NumberTheory.DirichletL.Detector.FinalAssemblyCollected`:18 | 1,465 | 8 |
| `OAI.SevenEighths.CenteredMomentEnergyCanonicalHighSource.actual_original_left_high_column`<br>`OAI.NumberTheory.DirichletL.Energy.CanonicalHighSource`:106 | `OAI.SevenEighths.CenteredMomentEnergyCanonicalHighPhysical.actual_high_physical`<br>`OAI.NumberTheory.DirichletL.Energy.CanonicalHighPhysical`:109 | 1,362 | 9 |
| `OAI.SevenEighths.CenteredMomentEnergyCanonicalRightSourceColumn.actual_original_right_high_column`<br>`OAI.NumberTheory.DirichletL.Energy.CanonicalRightSourceColumn`:327 | `OAI.SevenEighths.CenteredMomentEnergyCanonicalHighPhysical.actual_high_physical`<br>`OAI.NumberTheory.DirichletL.Energy.CanonicalHighPhysical`:109 | 1,358 | 9 |
| `OAI.SevenEighths.CenteredMomentEnergyCanonicalLowSource.actual_original_left_low_column`<br>`OAI.NumberTheory.DirichletL.Energy.CanonicalLowSource`:105 | `OAI.SevenEighths.CenteredMomentEnergyCanonicalLowPhysical.actual_low_physical`<br>`OAI.NumberTheory.DirichletL.Energy.CanonicalLowPhysical`:109 | 1,331 | 8 |
| `OAI.SevenEighths.CenteredMomentEnergyCanonicalRightSourceColumn.actual_original_right_low_column`<br>`OAI.NumberTheory.DirichletL.Energy.CanonicalRightSourceColumn`:109 | `OAI.SevenEighths.CenteredMomentEnergyCanonicalLowPhysical.actual_low_physical`<br>`OAI.NumberTheory.DirichletL.Energy.CanonicalLowPhysical`:109 | 1,327 | 8 |
| `OAI.SevenEighths.ProbeFinalAssembly.actual_nonfloor_cube_norm`<br>`OAI.NumberTheory.DirichletL.Detector.FinalAssemblyIntegral`:18 | `OAI.SevenEighths.ProbeFinalAssembly.actual_normalized_nonfloor_cube`<br>`OAI.NumberTheory.DirichletL.Detector.FinalAssemblyNormalized`:18 | 1,271 | 9 |


## Overlaps and transform priority

D = member of a duplicate cluster; W = thin-wrapper output; S = strict single-use lemma. The seven disjoint cells count source declaration outputs. Budgets are collapsed by physical source-command range, so multi-output commands do not multiply savings.


| Disjoint membership | GRH | Nonvanishing |
|---|---|---|
| D | 12 | 103 |
| W | 82 | 134 |
| S | 7229 | 8724 |
| DW | 2 | 2 |
| DS | 0 | 47 |
| WS | 13 | 27 |
| DWS | 0 | 1 |



| Token accounting | GRH | Nonvanishing |
|---|---|---|
| Unadjusted sum of three gross budgets | 743,801 | 1,259,043 |
| One transform per command: maximum category budget | 743,229 | 1,255,993 |
| Overlap budget excluded | 572 | 3,050 |


The union selects the maximum available category budget for each physical command. It does not add alternative transforms on the same command. It is an accounting ceiling over measured budgets, not a simultaneous transformation plan: folding chains and duplicate keepers can interact across commands.

For the restricted subsets, the following ordered W → D → S accounting gives marginal budgets without double counting. W is the plain identical wrapper subset; D requires an independent keeper and usable host; S is undecorated, body-position single use. The order is an accounting convention, not the implementation recommendation.


| Subset / marginal tokens | GRH | Nonvanishing |
|---|---|---|
| W | 52 | 338 |
| D | 59 | 3,241 |
| S | 738,004 | 1,246,494 |



| Initial folding cohort: fan-out ≤10 | Commands | Header-token budget |
|---|---|---|
| GRH | 1478 | 166,254 |
| Nonvanishing | 233 | 62,072 |


Recommended implementation order:

1. Hygienic folding of single-use lemmas, initially the body-use, undecorated, fan-out ≤10 cohort. It has the largest measured budget while bounding rebuild breadth. Preserve local parameters and verify the full kernel/axiom/statement gate after each batch; the budget alone does not establish feasibility.
2. Identical plain theorem/identity-alias wrappers. The 52 combined candidates have a 390-token command budget; this is a small implementation pilot, with use rewriting and implicit arguments still to validate.
3. Duplicate proof sharing without new imports. The combined usable alias estimate is 3,308 tokens; retain dependent shortest proofs’ prerequisites and check source ordering. Broader specialization/`simpa` wrapper elimination comes later because type equality is absent and use rewriting may expand terms.

## Independent alpha validation

Seed `20261205` chooses 50 Nonvanishing duplicate clusters uniformly without replacement. GRH has only seven clusters, so all seven were checked. Every sampled member was compared to its cluster representative using fresh raw compiled expressions and the independent checker, without passing normalized output or hashes to that checker. A changed-constant negative control was rejected for each cluster.


| Project | Clusters checked / agreed | Member comparisons / agreed | Negative controls rejected | Disagreements |
|---|---|---|---|---|
| GRH | 7 / 7 | 7 / 7 | 7 | 0 |
| Nonvanishing | 50 / 50 | 68 / 68 | 50 | 0 |


The vendored checker SHA-256 is `aeaf5bb572e21f157e3265b48665062fc433d78f3d1a555ececfe88a4ef62121`; Normalize SHA-256 is `a89967ba681a4d86252363b632a378514431ce21df23b8f96216119ff4ae5800`. Both came byte-for-byte from repository commit `ac026f495ec39e641236beb3bb7f59249e8d7194` on `phase0-a1`; that worktree was not edited. Alpha agreement validates the sampled equivalence relation, not the safety of a future source transform. Four proof-boundary regression tests pass.

## Reproduction, resources and evidence

[Reader and reproduction commands](../../stage2/README.md). GRH uses Lean 4.35.0, Nonvanishing 4.34.1. Source origins are GRH `72fead102f663d5c7a407964a13dc0cf9d977207` and openai/math `3344da59991ed94f9ba711217b29c1d760badfa6`, followed by the published Stage 1 cuts; these origins alone do not reconstruct the pruned results. Use the current publication provenance and artifact bindings.

- GRH: `${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate`; 7,249 files unchanged by size, nanosecond mtime and inode; all measured source/`.ilean` contents rehashed.

- Nonvanishing: `${HOME}/stage1-runs/generated-g-1204/nonvanishing-generated-A5/A/candidate`; 27,027 files unchanged by size, nanosecond mtime and inode; all measured source/`.ilean` contents rehashed.


Current aliases were resolved again after measurement. Every root module’s compiled imports match the frozen import database. Source, `.ilean`, compiled parts, external callee artifacts, import database, vendor files and raw outputs are SHA-256 bound. No baseline, current result, setup file or project cache was written or erased. Helper reader builds and outputs live under `~/stage2-runs/measure-1205`.


| Resource | Measurement |
|---|---|
| Project builds / transformed commands | 0 / 0 |
| Host free at start | approximately 49.4 GB |
| Minimum sampled host free | 39.253 GB (39253307392 bytes) |
| Host free after evidence export | 39.598 GB (39598227456 bytes) |
| Peak aggregate measured RSS | 8.672 GiB |
| Sum of recorded step wall times | 670.2 seconds |
| Paid API / hosted CI runs | 0 / 0 |
| Erased paths | none |


The 15 GB hard floor was not approached: admission requires >28 GB and the measurement controller stops at 27 GB, preserving an 11 GB reserve above the floor. RSS limit is 36 GiB. Resource totals include initial failed helper compilation and superseded analysis passes; the largest RSS was the first analysis before streaming normalized hashes into the command inventory. Other agents remained active, so host free-space change is not attributed entirely to this measurement. No merge was performed.

Evidence directory: [stage2-measure-2026-12-05](../evidence/stage2-measure-2026-12-05/README.md). Per project it contains full duplicate, wrapper, single-use and overlap ledgers; canonical normalized types for every duplicate member; random sample raw expressions and alpha decisions; command/range inventories; artifact bindings; and summary coverage exclusions. Shared files contain run receipts, resource/unchanged-result audit, vendor provenance and a hash manifest of full local raw outputs. Large raw module JSONL remains in the run directory and is not copied into Git.

## S2: measured source folding and wrappers (2026-12-05)

These are net changes to the retained Stage 1 closure results, after full candidate gates. Lines exclude blank/comment-only lines; tokens use the same LeanLean counter as S1. Files include empty retained modules. Compiler records are a net inventory difference, including recorded generated changes. Each step is incremental from the preceding published step. Held or failed candidates contribute no savings.

| Project | Step | Commands removed | Lines removed | Tokens removed | Net records removed | Closure files | Closure lines | Closure tokens | Rebuilds started |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nonvanishing | S1 input | 0 | 0 | 0 | 0 | 2924 | 338757 | 4268818 | 0 |
| nonvanishing | 100-fold pilot | 92 | 79 | 6105 | 92 | 2924 | 338678 | 4262713 | 67 |
| nonvanishing | additional folds | 0 | 0 | 0 | 0 | 2924 | 338678 | 4262713 | 16 |
| nonvanishing | identical wrappers | 2 | 2 | 8 | 4 | 2924 | 338676 | 4262705 | 2 |
| grh | S1 input | 0 | 0 | 0 | 0 | 803 | 298537 | 4492258 | 0 |
| grh | 100-fold pilot | 0 | 0 | 0 | 0 | 803 | 298537 | 4492258 | 41 |
| grh | additional folds | 0 | 0 | 0 | 0 | 803 | 298537 | 4492258 | 0 |
| grh | identical wrappers | 0 | 0 | 0 | 0 | 803 | 298537 | 4492258 | 0 |


The frozen pilots each contain the original 100 commands. A retry means a compiler-driven form fallback; it can succeed. Restores count commands ultimately withdrawn after fallback. Resource/time-held candidates are reported separately from semantic restores.

The GRH pilot is incomplete: 9 restored, 91 resource-held, zero accepted and no kernel replay. Held commands are not semantic failures, and an incomplete pilot does not permit scaling.

| Project | Accepted / 100 | Form retries | Ultimately restored | Retry % | Restore % | Compiler seconds | Median s/fold | Mean s/fold | Scale limit s/fold | Scale admitted |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nonvanishing | 92 | 70 | 8 | 70.0 | 8.0 | 4280.61 | 25.628 | 46.528 | 51.256 | True |
| grh | 0 | 49 | 9 | 49.0 | 9.0 | 2969.38 | n/a | n/a | n/a | False |


Compiler costs come from every Lake build receipt, including failed builds and controlled stops. Shared rebuild wall time is allocated in proportion to logged built/failed module durations, then split among finally accepted folds whose import fan-out reaches each compiled module. Modules caused only by ultimately restored folds and work without module timings are shared across active finally accepted folds. All wall time is conserved in the allocation. This is an explicit amortized allocation, not isolated per-lemma timing. Kernel replay and export are mandatory but reported separately from compiler rebuild cost. Scaling charges all additional compiler time against newly accepted folds, admits at most twice the pilot median, and withholds publication if its final restore rate reaches 20% or its mean cost exceeds that bound.

All publications passed incremental build, exact full-package source bytes, exact planned source inventory, generated-helper audit, structural caller-type/ordered-universe comparison, kernel replay, permitted-axiom audit and exact target statements. Compiler-generated appearances, disappearances and owner changes are recorded rather than blocking. The original Stage 1 current links were not promoted or edited.

No project kernel-replay or exact-target-statement failure was observed in the gates that ran. A build/resource-held candidate is not evidence that its unexecuted gate passes.

Caller-type review found that Lean `Expr.eqv` ignores binder annotations. The reader now uses structural equality after binder alpha-renaming, retaining annotations. Six controls on each pinned Lean version cover unchanged types, alpha-renamed binders, implicit/instance annotation changes, statement changes and ordered universe changes. The first accepted Nonvanishing pilot was separately rechecked with this stricter reader before scaling. Computational aliases additionally require a native certificate of a monomorphic identity/eta body, identical named binder interfaces and structural alpha-equal types; only these planned aliases may expand in non-target caller types. The target statement gate is unchanged.

Safety holds: cross-module proof relocation, captured section/result-forall parameters, partial/context-dependent applications, explicit universe applications, unsupported implicit expressions, retained attributes/instances, changed instance scopes, statement uses, chains and overlapping edits. Wrapper interface mismatches, unsupported dot receivers, moved references and unmapped users are held. These holds are not measured savings. Source proof failures are restored, with exact diagnostics in the evidence.

nonvanishing pilot estimate: 11174 S1 header-budget tokens for its accepted subset; 6105 actual net tokens. Typed `have` forms repeat the statement and hygienic aliases add tokens, so gross header budgets are not net savings.

nonvanishing source-fold screening produced 1460 positive, independent plans. Screening holds: {"auto/section/result-forall parameters need separate instantiation": 594, "caller proof has an intervening instance context": 33, "compiled application is absent, repeated or not saturated": 56, "compiled implicit argument needs unsupported expression": 10, "compiled local is not source-visible": 3, "complex named argument": 3, "explicit application/universe or projection syntax": 10, "fold chain reserved for later fresh inventory": 514, "nested/overlapping source use reserved for fresh inventory": 1, "non-atomic or context-dependent source argument": 1582, "nonpositive rendered token saving for typed have": 39, "partial source application": 8}. Cross-module relocation is not implemented by this pilot.

| nonvanishing pilot final restore cause | Commands |
| --- | --- |
| heartbeat limit (module group where ambiguous) | 3 |
| type/universe elaboration | 3 |
| typed fallback has nonpositive net saving | 2 |


Exact diagnostics and source locations are in the pilot result/repair evidence. Module-group restoration is conservative and does not prove each withdrawn fold individually caused the error. Compiler retries that subsequently pass are excluded from this restore table.

nonvanishing scale: 0 additional accepted commands across controllers (0 in the latest controller); 1361 held; 1628.72 compiler seconds across all controllers, including stopped attempts; n/a seconds/accepted command across controllers. Hold reasons: {"stage stopped at build: BudgetExceeded('candidate incremental rebuild time budget exhausted')": 1361}.

4 commands were withdrawn during compiler repair before an incomplete batch stopped; these are not accepted removals, and that incomplete cohort has no final accepted-fold cost or quality result. IDs: 9455, 13014, 13016, 16143.

| Compiler withdrawal before incomplete stop | Commands |
| --- | --- |
| heartbeat limit (module group where ambiguous) | 1 |
| type/universe elaboration | 3 |


nonvanishing wrappers: 2 additional accepted commands across controllers (0 in the latest controller); 34 held; 759.42 compiler seconds across all controllers, including stopped attempts; 379.712 seconds/accepted command across controllers. Hold reasons: {"disk admission": 3, "time admission": 31}.

Accepted wrapper provenance records 223 rewritten references in 12 source files. The full cumulative candidate passed 129 caller-context checks.

nonvanishing wrapper preflight: 34/164 source wrappers eligible, 256 predicted net tokens before building. This is a proposal, not accepted saving. Holds: {"already folded": 2, "attribute/syntax/unmapped source reference": 11, "definition alias binder names differ; named-argument rewrite needed": 1, "reference moved into an accepted fold; fresh inventory needed": 2, "statement is not known identical": 99, "unmapped compiled user": 15}.

Every remaining eligible wrapper is also disk-refused independently of the time slots. Smallest requirement: 30787736248 free bytes versus 29221724160 observed; smallest shortfall 1566012088.

Before accepting the two aliases, the original wrapper proposal contained 36 commands and 264 predicted net tokens. The latest proposal excludes those accepted aliases.

grh pilot estimate: 0 S1 header-budget tokens for its accepted subset; 0 actual net tokens. Typed `have` forms repeat the statement and hygienic aliases add tokens, so gross header budgets are not net savings.

grh source-fold screening produced 164 positive, independent plans. Screening holds: {"auto/section/result-forall parameters need separate instantiation": 2290, "caller proof has an intervening instance context": 9, "compiled application is absent, repeated or not saturated": 6, "compiled implicit argument needs unsupported expression": 19, "compiled local is not source-visible": 37, "complex named argument": 3, "dot-notation or non-identifier reference": 1, "explicit application/universe or projection syntax": 63, "fold chain reserved for later fresh inventory": 46, "non-atomic or context-dependent source argument": 250, "nonpositive rendered token saving": 1, "nonpositive rendered token saving for typed have": 1}. Cross-module relocation is not implemented by this pilot.

| grh pilot final restore cause | Commands |
| --- | --- |
| case analysis / missing inferred expected type | 2 |
| grewrite caller-context failure | 1 |
| grind proof failure | 1 |
| layout/parser and consequent type errors | 1 |
| typed fallback has nonpositive net saving | 2 |
| unsolved proof goals | 2 |


Exact diagnostics and source locations are in the pilot result/repair evidence. Module-group restoration is conservative and does not prove each withdrawn fold individually caused the error. Compiler retries that subsequently pass are excluded from this restore table.

grh wrappers: 0 additional accepted commands across controllers (0 in the latest controller); 1 held; 0 compiler seconds across all controllers, including stopped attempts; n/a seconds/accepted command across controllers. Hold reasons: {"disk admission": 1}.

grh wrapper preflight: 1/97 source wrappers eligible, 44 predicted net tokens before building. This is a proposal, not accepted saving. Holds: {"statement is not known identical": 95, "target theorem": 1}.

Every remaining eligible wrapper is also disk-refused independently of the time slots. Smallest requirement: 40899472630 free bytes versus 29000929280 observed; smallest shortfall 11898543350.

Saved 91-command pilot resume admission: 29000929280 free bytes, 40284553474 required, 11283624194 short. No project copy or build.

The original Nonvanishing 100-command S1 header-budget estimate was 13,357 tokens; the 92 accepted subset estimated 11,174 and saved 6,105 net tokens. The earlier GRH pilot attempt stopped before kernel replay at 32,102,592,512 free bytes versus 40,323,600,934 required. The earlier Nonvanishing scaling copy refusal was 29,377,499,136 versus 29,560,505,344 required; its generic remaining-run holds followed that resource stop. No incomplete candidate is counted as a publication.

Local outputs: {"grh": null, "nonvanishing": "${HOME}/stage2-runs/fold-s2-1205/nonvanishing/wrappers-0002-001"}. Reproduce from the S1 artifact pins in this report and the exact source plans in [S2 evidence](../evidence/stage2-folding-2026-12-05/README.md); see [the bounded controllers](../../stage2/README.md). Local run root: `${HOME}/stage2-runs/fold-s2-1205`. No baseline rebuild, merge or paid API/hosted CI run was performed.

| Resource | Value |
| --- | --- |
| Minimum sampled host free bytes through evidence export | 28342886400 |
| Peak measured aggregate RSS GiB | 14.046 |
| Host free after evidence export bytes | 29025435648 |
| RSS hard limit GiB | 36 |
| Free-space hard floor bytes | 15000000000 |
| Live shutdown threshold bytes | 27000000000 |


| Project | Stage | Supervisor wall seconds (all attempts) | Peak aggregate RSS GiB | Minimum sampled free bytes |
| --- | --- | --- | --- | --- |
| grh | pilot | 3649.51 | 14.036 | 32151662592 |
| grh | wrappers | 12.6 | 2.197 | 28967526400 |
| nonvanishing | pilot | 6122.71 | 10.098 | 40475947008 |
| nonvanishing | scale | 1852.17 | 10.084 | 29377249280 |
| nonvanishing | wrappers | 1747.86 | 9.083 | 28802052096 |


Host free-space pairs for every finished unpublished workspace cleanup are in the [cleanup ledger](evidence/stage2-folding-2026-12-05/cleanup-ledger.json). Failed candidates' reconstructible root source copies were also erased against an exact hash manifest: 65,131 files, host 29,509,009,408 → 29,546,835,968 bytes (+37,826,560). Volatile bytecode in eight finished unpublished controller runtimes: 774 files, host 29,307,117,568 → 29,332,054,016 (+24,936,448). Frozen sources and manifests, dependency/helper caches, setup state outside erased private build trees, receipts, logs, provenance and evidence remain. Host deltas include other jobs and are not inferred from APFS allocated sizes.

Validation: the exact workflow planner command passed 119 checks locally. The four portable native tests passed on each pinned compiler (4.34.1: 120.193 s; 4.35.0: 89.777 s), including strict context negatives, certified alias negatives, a shadowed-callee wrapper with rebuilt reference bindings, and three source-fold forms with kernel replay. No hosted Actions run was started; Linux Bubblewrap/full-tier parity was not reproduced on this Mac. The workflow retains its existing 22 runner-minute cap.

Closing resource check after all controllers stopped: 26847125504 host free bytes. This is below the 27 GB heavy-job stop threshold; no further project copy/build/export is started. Remaining work is the bounded report/Git publication. The 15 GB hard floor remains protected. See [session-close.json](../evidence/stage2-folding-2026-12-05/session-close.json).


## S2 continuation after workspace cleanup (2026-12-05)

Applied the standing rule to all 28 finished unpublished S2 attempts: 25 private
workspaces erased, three already absent. The stopped 50-fold workspace is gone.
Both published S2 workspaces, baselines, current links, records and cache children
remain. The audit found zero failed-workspace references in 9,709 protected setup
files and 31 symlinks. Host free space was 24,827,863,040 bytes before the first
erase and 18,551,271,424 immediately after the last; other jobs remained active.
These are net host readings, not an isolated deletion gain or allocated-size sum.
Every individual before/after pair and exact erase-manifest hash is in the
[continuation ledger](../evidence/stage2-continuation-2026-12-05/README.md).

| Transform | New accepted commands | New net tokens saved | Resource result |
| --- | ---: | ---: | --- |
| Nonvanishing folds | 0 | 0 | 100-fold prefix needs 32,670,071,826 free bytes; 19,042,353,152 observed; 13,627,718,674 short |
| Nonvanishing remaining 34 wrappers | 0 | 0 | Smallest needs 30,787,736,248; 19,042,353,152 observed; 11,745,383,096 short |
| GRH | 0 | 0 | Saved pilot needs 40,284,553,474; not started |

Current source/reference refresh leaves 1,352 provisional fold candidates in
seven module-grouped batches of 159–200. Current native application metadata is
still required before a build. A smaller admitted prefix must contain at least
100; smaller bisections require an actual compiler failure. The four final
compiler restores and all 1,628.7215296 seconds from the stopped scale batch carry
forward. Retried forms are not counted as restores. The pilot median and 2x
scaling bound remain 25.6282317 and 51.2564633 compiler seconds per accepted fold.

The controller now admits the full copy/source/rebuild/audit/gate/publication
window before copying and prevents the build from borrowing the 600-second audit,
1,500-second Nonvanishing gate and 180-second publication reserve. It freezes an
explicit deadline within eight hours instead of the earlier dated time slots.
The launcher refused before creating a runtime copy. No new project build or
kernel/statement gate ran, so there is no new accepted saving or soundness finding.
The retained Nonvanishing total remains 94 commands / 81 lines / 6,113 tokens /
96 net compiled records. Both S1 snapshots, all 3,727 compiled module bindings,
current links and published S2 receipts match their retained evidence.

All 25 focused Stage 2 Python checks pass. The complete local planner command
ran 127 tests; seven existing checks hit production disk admission (five assertion
failures and two errors), while 120 passed. Guards were unchanged. Native compiler
fixtures were not rerun under refused admission. See the continuation evidence
for raw logs and subsequent hosted check status.

Hosted planner-only validation passed [all 127 tests](https://github.com/obartra/proof-reducer-dev/actions/runs/47560200093) at `39bbb3b26c50beb0eb365500b14e084fd878b98b`. The planner ran for nine seconds with a two-minute cap; both compiler jobs were skipped. The confirmed free quota was used. This does not claim a new project gate or full-tier compiler run.

## SanDisk continuation — 2026-12-06

The verified migration and exact internal duplicate proposal are in [the migration report](STAGE2-SANDISK-2026-12-06.md). The following changes are incremental from the copied 94-command Nonvanishing publication. No new project baseline was built. All project workspaces, baselines and helper/dependency caches are on the same APFS volume.

| Project / step | New commands removed | Lines removed | LeanLean tokens removed | Net compiled records removed | Closure files after | Closure lines after | Closure tokens after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nonvanishing / 159-fold module batch | 149 | 214 | 11542 | 148 | 2924 | 338462 | 4251163 |
| Nonvanishing / four-wrapper group | 4 | 10 | 136 | 4 | 2924 | 338452 | 4251027 |

The batch attempted 159 new folds. Forty needed a new compiler-driven typed-have retry; 37 of those ultimately passed. Ten folds were withdrawn after fallback: eight typed-have failures (including one parser/layout issue) and two nonpositive rendered savings. Current-cohort retry rate: 40/159 = 25.2%; final restore rate: 10/159 = 6.3%. The controller's cumulative restore guard also includes four prior scale withdrawals: 14/163 = 8.59%, below 20%. Successful retries are not counted as final failures. Exact diagnostics and source locations are in [the repair records](../evidence/stage2-drive-2026-12-06/nonvanishing/scale-drive-1206-001/repairs.json).

For the 149 accepted new folds, the S1 upper-bound estimate was 18,889 tokens; exact rendered saving is 11,542 (61.1%). The earlier 92-fold pilot saved 6,105 versus its 11,174-token estimate (54.6%). Estimates are not added to accepted savings.

Build rounds: 39. Compiler time this controller: 3968.786 s (26.636 s/new accepted fold). The cumulative cost guard charges another 1628.722 s from prior unpublished scale attempts: 5597.507 s / 149 = 37.567 s/fold, below the frozen 51.256-second limit (twice the 25.628-second pilot median). Transaction wall: 4992.809 s; supervisor wall: 84.39 min.

Build, exact source bytes, exact planned source inventory, caller contexts, rewritten bindings, fresh kernel replay, permitted-axiom audit and exact target statements passed. No kernel or target-statement failure occurred. The current cumulative S2 candidate has 243 removed source commands and 244 net removed compiled records. Generated-helper provenance versus the S1 input records 41 appearances and 42 disappearances; these are cumulative changes, not additional source removals.

The remaining 1,193 fold plans were held by the allocated continuation's full-finalization time reserve so wrappers and GRH could run before the block deadline. This is a time hold, not a disk refusal or a semantic restore. The module batch used a 5,970,323,204-byte growth estimate plus finalization; minimum recorded external free was 495,734,177,792 bytes, peak RSS 10.484 GiB (driver receipt; supervisor sampling is 10.472 GiB). No internal payload was erased.

A withdrawal exposed a layout bug in the fallback renderer: raw statement indentation was stripped before dedenting, then a multi-line `let` type was placed after `have h :` on the same line. The fix dedents raw type text before stripping and puts multi-line annotations in their own parenthesized layout block. It passes 135 pure checks and all four native controls on each pin (4.34.1: 190.633 s; 4.35.0: 153.483 s), including the new stock-kernel fold and exact compiled target-context comparison. The project command stayed withdrawn in this frozen batch; no recovery saving is claimed. The subsequent pilot-window scheduling change passes 136 pure checks and preserves all copy/source/inventory/kernel/publication reserves.

Compact [status/gate/provenance evidence](../evidence/stage2-drive-2026-12-06/bindings.json) binds the full raw drive records by SHA-256. Full compiled/build payload stays on the drive. The wrapper result below is complete. GRH follows it; only published results contribute savings.

The first 34-wrapper candidate was compiler-rejected because `.ilean` omitted a short-name reference inside a `norm_num` annotation. Deleting `OAI.RayFourExpansion.O` made `O` ambiguous among four opened namespaces at `GaussSum/CompletedExpansion.lean:441`. The failed private workspace was cleaned. A broad 17-wrapper retry was deliberately stopped after measured throughput projected beyond its reserved build window; no accepted saving or semantic restore is counted. Its SIGTERM sender/reason, quiescence and cleanup are recorded. One smaller whole-transaction-admitted group subsequently published, as recorded below. See [the missing-reference finding](../evidence/stage2-drive-2026-12-06/nonvanishing/wrappers-drive-1206-001/missing-hint-reference-finding.json).

The four-wrapper group passed build, exact source/inventory, 309 surviving caller contexts, rewritten bindings, fresh kernel replay, axioms and exact statements, then published. It removes 10 lines / 136 tokens /four net records. Current cumulative Nonvanishing S2: 247 source commands / 305 lines / 17,791 tokens / 248 net records. Closure after: 2,924 files / 338,452 lines / 4,251,027 tokens. Generated-change counts remain 41 appearances / 42 disappearances versus S1; not additional incremental source removals.

The final wrapper candidate used one rebuild (2933.972 s), transaction 3582.214 s; supervisor 60.50 min / 10.970 GiB peak. Across all four wrapper candidates in this drive continuation, 4 rebuilds consumed 5216.955 compiler seconds, including the compiler-rejected full batch and both deliberate scheduling stops. Thirty wrappers are whole-transaction time-held. No new wrapper command was finally restored by a completed singleton bisection; the omitted-hint alias remains kept among the held cohort.

GRH's saved 91-command pilot refreshed from copied compiled inputs in 25.431 s, without a baseline build. The published result and final admission are below. NN's 100–200 floor remains unchanged.


### Published GRH pilot and closing admission — 2026-12-07

The frozen 100-fold GRH pilot publishes 88 folds after 12 ultimate restores.
Accepted commands save 34 lines / 6,840 LeanLean tokens / 118 net compiled records.
Closure: 803 files, 298,537 →298,503 lines, 4,492,258 →4,485,418 tokens.
The accepted subset's S1 estimate was 11,420 tokens; measured saving is 59.9%.
Build, exact source/inventory, 71 caller contexts, rewritten bindings, fresh kernel
replay, axiom audit and exact target statements passed before publication. No
project kernel or target-statement failure occurred.

| Cumulative published S2 | Commands | Lines removed | LeanLean tokens removed | Net compiled records removed |
| --- | ---: | ---: | ---: | ---: |
| Nonvanishing folds | 241 | 293 | 17647 | 240 |
| Nonvanishing wrappers | 6 | 12 | 144 | 8 |
| GRH folds | 88 | 34 | 6840 | 118 |
| GRH wrappers | 0 | 0 | 0 | 0 |

GRH's full pilot: 64/100 form retries (64%), 12/100 ultimate restores (12%).
Ten restores are fallback proof/context failures, two have nonpositive rendered
savings; the current retry contributes three of those ten, including one layout
parse failure. No successful retry is counted as a restore. All 54 historical
pilot rebuilds are charged: 6,184.828 compiler seconds / 88 =70.282 s/fold. The
allocated per-fold pilot median is 42.692 seconds, giving the frozen subsequent
scale limit 85.384 seconds. Quality and cost admit scaling; time does not.
The latest controller has 12 rebuilds / 2,318.794 compiler seconds, transaction
4,224.759 seconds, supervisor 70.79 minutes, peak aggregate RSS 18.359 GiB.
Generated-helper provenance records 214 appearances and 244 disappearances;
source removals remain exactly the plan. These generated changes are not added
to the source-command count.

At final admission, 1,684.739 seconds remained in the original fixed block ending
2026-12-07T02:39:34Z. Even a best-case 120-second rebuild needs 3,180 seconds for
Nonvanishing or 3,580 for GRH with every transaction reserve. The shortfalls are
1,495.261 and 1,895.261 seconds. No copy, native project refresh or rebuild was
started. The provisional 1,193 Nonvanishing folds, 30 wrappers, 64 GRH nonpilot
folds and one eligible identical GRH wrapper remain time-held; refreshed metadata
is required before a future run. This is not a disk admission failure.

| Drive continuation controller | Supervisor wall min | Peak RSS GiB | Minimum external free bytes | Minimum internal free bytes |
| --- | ---: | ---: | ---: | ---: |
| Nonvanishing 149-fold publication | 84.39 | 10.484 | 495734177792 | older separately sampled host readings only |
| Nonvanishing four-wrapper publication | 60.50 | 10.970 | 489847701504 | older separately sampled host readings only |
| GRH 88-fold publication | 70.79 | 18.359 | 483212079104 | 39629897728 (continuous guard) |

The local drive monitor recorded 282 drive-attributed system-log entries, zero
severe resets/disconnects/I/O/corruption events, and no failure marker. It was
stopped only after local controllers released the heavy slot. Closing host free:
483,239,493,632 external and 40,264,572,928 internal bytes. Five private unpublished
drive workspaces were erased; their measured host deltas sum to 4,654,768,128
bytes, including other writers. Every before/after pair is retained in the
[cleanup ledger](../evidence/stage2-drive-2026-12-06/closing/cleanup-ledger-drive.json).
No internal migration payload, baseline, published result, cache or record was
erased.

### Computational caller scope

An unchanged computational caller type and unchanged target statement do not
alone certify the caller's value after copying unqualified source. New folds
therefore hold computational callers pending a separate value-preservation
certificate; lemma/theorem callers remain eligible. The native control uses
`Classical.choose`: a global `f = 1` can be captured by the caller's local `f`,
changing its chosen value while a weak target and caller type remain equal.
This is a gate-scope limitation, not an observed project kernel failure.

The two previously published Nonvanishing data callers were manually reviewed.
`weight_smooth` into `profile` changes a proof field of unchanged Schwartz data;
`gramNumeratorData_nonempty k` into `gramNumeratorData k` uses the same explicit
parameter and same `Nonempty` proposition. No conflicting binding was found.
Those published results remain retained. A read-only identifier screen covered
all 241 accepted Nonvanishing folds and 90 pending GRH plans (a superset of the
finally accepted 88); its 12/10 potential flags have proof callers. This screen
is not a general value-equivalence certificate. See the
[screen and manual review](../evidence/stage2-drive-2026-12-06/closing/source-capture-audit.json).

Pure checks: 141 pass locally and in the hosted planner. Four existing native
controls already passed on both pins; the added fifth capture control is delegated
to [the capped full workflow](https://github.com/obartra/proof-reducer-dev/actions/runs/47733902958)
on product code `d166f4969c76b51c874b29e6b8e7feb84e6887e2`. Local native rerun is held
to preserve the hosted-check/report window. The full workflow has a 22-runner-minute
cap; three prior planner-only dispatches have a combined six-minute worst-case cap.
Final hosted outcomes are recorded below after completion, without counting skipped
compiler jobs as passes.


### Hosted CI limit and native fallback

[Full workflow 47733902958](https://github.com/obartra/proof-reducer-dev/actions/runs/47733902958)
ran on `d166f49`: planner 141/141 passed; Lean 4.35.0 kernel suite 12/12 passed
in 415.611 s. The ten-minute compiler job timed out during native-control setup,
before those tests completed. Exact response: `The operation was canceled.`
Full tier and Lean 4.34.1 were skipped. They are not reported as passes. This was
a CI job time limit, not a project kernel or target-statement finding.

The full workflow allocation is now 2+14+14 =30 runner minutes; compiler jobs
remain sequential. YAML parsing, the cap and dependency checks pass. No second
full workflow starts in this fixed block. Three earlier planner jobs took
11/11/10 s, this planner 11 s, this compiler job 617 s including cancellation
cleanup. Rounding each completed job up to a minute gives 15 minutes. A final
planner-only dispatch has a two-minute cap, for at most 17 minutes, within 30.

The added native capture control passed locally on 4.35.0 (108.206 s), using the
cached pinned reader and fresh stock kernel replay. The combined 180-second
control allocation then left only 71.942 s for 4.34.1 and stopped it; no assertion
failure occurred. That process group was quiescent before retrying only 4.34.1
with its own 180-second allowance. The test-source and transform hashes remain
unchanged. No project baseline was rebuilt. The retry outcome is recorded below.


The 4.34.1-only native retry passed (110.249 s). Thus the added fifth control
passes on each pin, with fresh stock kernel replay and exact compiled caller/
target type comparison. The four earlier controls passed separately on each pin
at `45432fa`; a complete same-head five-control hosted suite did not finish and
is not claimed. Current folding/test hashes are bound by the native result receipts.
The interrupted second-pin fixture payload and every receipt/log remain evidence.

[Final planner-only workflow 47735791714](https://github.com/obartra/proof-reducer-dev/actions/runs/47735791714)
passes 141/141 on `541cea516b48efec4c6f276e4c9671e79aff40b3`; both compiler jobs are
explicitly skipped. Later changes are documentation/evidence only. The block's
completed hosted jobs total 670 seconds, or 16 minutes when each job is rounded
up separately; no further dispatch. This is a conservative time ledger, not a
billing-API claim. The confirmed free quota/$0 limit remains the cost basis.

The fallback monitor recorded one further attributed event, zero severe events,
and no failure marker. Final local-job host reading: external 483223162880 and
internal 40225554432 bytes. Internal originals remain intact. Exact native logs,
CI logs/statuses, timeout annotation, time-admission and minute ledger are in
[the evidence bindings](../evidence/stage2-drive-2026-12-06/bindings.json). The default
30-minute full workflow has not been rerun; Linux full-tier and second-pin kernel
coverage remain incomplete for this continuation.


| Measured transform cohort | Tokens saved | Charged compiler seconds | Tokens per compiler second |
| --- | ---: | ---: | ---: |
| New Nonvanishing 149 folds, including earlier failed scale work | 11542 | 5597.507 | 2.062 |
| New Nonvanishing four wrappers, including failed/stopped wrapper candidates | 136 | 5216.955 | 0.026 |
| GRH frozen 100-fold pilot, 88 accepted, all historical rebuilds | 6840 | 6184.828 | 1.106 |

These cohorts support module-grouped folds before further wrappers on
Nonvanishing; they are not a controlled comparison across proof graphs. Native
fixture, source refresh and kernel/audit time are separate from compiler time.
The earlier v2 closing-space checkpoint is also preserved separately with its
original committed SHA binding; v3's final reading does not replace that record.
