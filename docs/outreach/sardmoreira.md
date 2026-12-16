# SardMoreira: target-relative maintainer report

At [commit 2786449](https://github.com/urkud/SardMoreira/tree/2786449df1be8e744079aec91b2fdc7e9715264b), with Lean 4.36.0, proof-reducer v0.4.0 accepted 69 source-command removals for `dimH_image_le_sardMoreiraBound_of_finrank_le`. All 69 are public lemma/theorem declarations; zero are internal. The emitted project and independently applied complete patch series pass build, stock kernel replay, axiom audit, exact target statements, source inventory and root data identity checks. This establishes preservation of the selected target, not the project's whole public API.

10 accepted declarations lie in `SardMoreira/Unused.lean`; 59 lie outside it. The repository deliberately keeps an `Unused.lean` collection, so absence from this target does not establish that the author wants a lemma deleted. This report lists only the 59 outside that collection. The [complete split](../evidence/unattended-takeover-Sard-outreach-split.json) records every accepted name inside and outside it, grouped by file.

Closure savings are 5,070 LeanLean tokens and 397 nonblank, non-comment lines across nineteen files. Whole-package savings are 7,442 tokens and 588 such lines across 23 files. These totals cover all 69 accepted removals, including Unused.lean; they are not savings for the outside-only list below. [Fresh full-gate evidence](../evidence/unattended-takeover-Sard-phase3-certification.json).

The README describes moving material into Mathlib; useful APIs and supporting lemmas may therefore deserve retention. No AGENTS.md was present at this pin. This is a local report for review, with no patch offer or upstream contact. The [historical 68-command report](sardmoreira-historical-v020.md) remains separate.

## Accepted names outside Unused.lean

For each name, “unreached” means its mapped compiled constants are outside the selected target's cone and no surviving source reference requires its command after the joint removal fixed point. The complete proposed set subsequently passed every gate; this is not a claim that arbitrary subsets pass.

### `SardMoreira/Chart.lean` (1)

- `Moreira2001.chartImplicitData_rightDeriv_apply_ker` (input line 46): unreached by the selected target and retained source.

### `SardMoreira/ConstantRank.lean` (1)

- `HasStrictFDerivAt.eventually_apply_toOpenPartialHomeomorphRangeProdKer_symm_eq` (input line 47): unreached by the selected target and retained source.

### `SardMoreira/ContDiff.lean` (5)

- `fderiv_curry` (input line 27): unreached by the selected target and retained source.
- `ContDiffOn.continuousAt_iteratedFDerivWithin` (input line 35): unreached by the selected target and retained source.
- `OpenPartialHomeomorph.injective_fderiv_symm` (input line 174): unreached by the selected target and retained source.
- `OpenPartialHomeomorph.iteratedFDeriv_symm_eq_taylorLeftInv` (input line 228): unreached by the selected target and retained source.
- `FormalMultilinearSeries.compAlongOrderedFinpartition_sub_compAlongOrderedFinpartition_isBigO` (input line 251): unreached by the selected target and retained source.

### `SardMoreira/ContinuousMultilinearMap.lean` (3)

- `ContinuousMultilinearMap.prod_add_prod` (input line 19): unreached by the selected target and retained source.
- `ContinuousMultilinearMap.prod_sub_prod` (input line 40): unreached by the selected target and retained source.
- `ContinuousMultilinearMap.compContinuousLinearMap_sub` (input line 52): unreached by the selected target and retained source.

### `SardMoreira/ImplicitFunction.lean` (15)

- `HasStrictFDerivAt.toOpenPartialHomeomorphProd_apply` (input line 144): unreached by the selected target and retained source.
- `HasStrictFDerivAt.toOpenPartialHomeomorphProd_symm_apply_self` (input line 159): unreached by the selected target and retained source.
- `HasStrictFDerivAt.apply_apply_toOpenPartialHomeomorphProd_symm` (input line 164): unreached by the selected target and retained source.
- `HasStrictFDerivAt.apply_toOpenPartialHomeomorphProd_symm` (input line 171): unreached by the selected target and retained source.
- `HasStrictFDerivAt.hasStrictFDerivAt_toOpenPartialHomeomorphProd_symm` (input line 185): unreached by the selected target and retained source.
- `HasStrictFDerivAt.hasStrictFDerivAt_comp_toOpenPartialHomeomorphProd_symm` (input line 195): unreached by the selected target and retained source.
- `HasStrictFDerivAt.toOpenPartialHomeomorphRangeProdKer_eq_prod` (input line 234): unreached by the selected target and retained source.
- `HasStrictFDerivAt.toOpenPartialHomeomorphRangeProdKer_apply` (input line 247): unreached by the selected target and retained source.
- `HasStrictFDerivAt.toOpenPartialHomeomorphRangeProdKer_apply_fst` (input line 252): unreached by the selected target and retained source.
- `HasStrictFDerivAt.toOpenPartialHomeomorphRangeProdKer_apply_snd` (input line 257): unreached by the selected target and retained source.
- `HasStrictFDerivAt.hasStrictFDerivAt_toOpenPartialHomeomorphRangeProdKer` (input line 266): unreached by the selected target and retained source.
- `HasStrictFDerivAt.prodEquivOfIsTopCompl_symm_apply_toOpenPartialHomeomorphRangeProdKer_symm` (input line 275): unreached by the selected target and retained source.
- `HasStrictFDerivAt.hasStrictFDerivAt_projectionOntoL_toOpenPartialHomeomorphRangeProdKer_symm` (input line 287): unreached by the selected target and retained source.
- `HasStrictFDerivAt.toOpenPartialHomeomorphOfFredholmPackage_eq` (input line 343): unreached by the selected target and retained source.
- `HasStrictFDerivAt.exists_eq_add_of_ker_eq_bot` (input line 364): unreached by the selected target and retained source.

### `SardMoreira/LebesgueDensity.lean` (7)

- `absolutelyContinuous_volumeIoiPow_left` (input line 25): unreached by the selected target and retained source.
- `MeasurableEmbedding.quasiMeasurePreserving_iff_comap` (input line 46): unreached by the selected target and retained source.
- `MeasureTheory.QuasiMeasurePreserving.subtypeVal_volumeIoiPow` (input line 58): unreached by the selected target and retained source.
- `exists_absolutelyContinuous_forall_pos_exists_lt_gt` (input line 97): unreached by the selected target and retained source.
- `Metric.biInter_lt_rat_closedBall` (input line 361): unreached by the selected target and retained source.
- `MeasurableSet.setOf_tendsto_measure_inter_closedBall_div` (input line 483): unreached by the selected target and retained source.
- `Besicovitch.ae_tendsto_measure_sectl_inter_closedBall_div` (input line 498): unreached by the selected target and retained source.

### `SardMoreira/LocalEstimates.lean` (2)

- `UniformSpace.Completion.hasFDerivAt_coe` (input line 15): unreached by the selected target and retained source.
- `isLittleO_norm_rpow_add_one_of_fderiv_of_density_point_of_apply_eq_zero` (input line 174): unreached by the selected target and retained source.

### `SardMoreira/MeasureBallSemicontinuous.lean` (1)

- `continuousWithinAt_Iic_measure_ball` (input line 33): unreached by the selected target and retained source.

### `SardMoreira/MeasureNNReal.lean` (1)

- `NNReal.volume_def` (input line 14): unreached by the selected target and retained source.

### `SardMoreira/NormedSpace.lean` (5)

- `NNReal.norm_smul` (input line 11): unreached by the selected target and retained source.
- `NNReal.nnnorm_smul` (input line 14): unreached by the selected target and retained source.
- `NNReal.enorm_smul` (input line 17): unreached by the selected target and retained source.
- `NNReal.nndist_smul` (input line 23): unreached by the selected target and retained source.
- `NNReal.edist_smul` (input line 26): unreached by the selected target and retained source.

### `SardMoreira/OuterMeasureDeriv.lean` (3)

- `MeasureTheory.Measure.outerMeasure_null_of_forall_le_mul_ae_null` (input line 184): unreached by the selected target and retained source.
- `MeasureTheory.Measure.outerMeasure_null_of_null_of_forall_exists_le_mul` (input line 225): unreached by the selected target and retained source.
- `MeasureTheory.Measure.measure_image_le_mul` (input line 261): unreached by the selected target and retained source.

### `SardMoreira/ToMathlib/ImplicitParametric.lean` (6)

- `LinearMap.coprod_def` (input line 53): unreached by the selected target and retained source.
- `ImplicitFunctionData.rightDeriv_parametric_apply_ker` (input line 191): unreached by the selected target and retained source.
- `ImplicitFunctionData.fst_implicitFunction_parametric_eventuallyEq_fst_snd` (input line 201): unreached by the selected target and retained source.
- `ImplicitFunctionData.fst_implicitFunction_parametric_eventuallyEq_fst` (input line 212): unreached by the selected target and retained source.
- `ImplicitFunctionData.apply_implicitFunction_parametric_eventuallyEq_fst` (input line 222): unreached by the selected target and retained source.
- `ImplicitFunctionData.apply_implicitFunction_parametric_eventuallyEq_const` (input line 232): unreached by the selected target and retained source.

### `SardMoreira/UpperLowerSemicontinuous.lean` (9)

- `Topology.continuousWithinAt_toLower_comp_iff` (input line 14): unreached by the selected target and retained source.
- `Topology.continuousWithinAt_toUpper_comp_iff` (input line 18): unreached by the selected target and retained source.
- `Topology.continuousAt_toLower_comp_iff` (input line 22): unreached by the selected target and retained source.
- `Topology.continuousAt_toUpper_comp_iff` (input line 26): unreached by the selected target and retained source.
- `Topology.continuousOn_toLower_comp_iff` (input line 30): unreached by the selected target and retained source.
- `Topology.continuousOn_toUpper_comp_iff` (input line 34): unreached by the selected target and retained source.
- `Topology.continuous_toLower_comp_iff` (input line 38): unreached by the selected target and retained source.
- `Topology.continuous_toUpper_comp_iff` (input line 41): unreached by the selected target and retained source.
- `LowerSemicontinuousOn.exists_isMinOn'` (input line 47): unreached by the selected target and retained source.

## Keeping APIs

Put one fully qualified declaration name per line in `keep.txt`, then add `--keep keep.txt` to the report or trim command. This retains those named APIs while the ordinary dependency and source-reference protections remain active. Regenerate the report and rerun the full gate for a changed keep set; the receipts above apply to the complete recorded 69-command set.
