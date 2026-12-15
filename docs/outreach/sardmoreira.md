# SardMoreira: historical target-relative removals

The measurements below are historical, under the prior gate policy. Current main
was checked at the same commit on 13 December; the new internal-only diagnostic
report completed with no candidates in its mapped scope. The corrected gate is blocked, so no new verified
internal-only patch series or release is claimed.

Commit: [`2786449df1be8e744079aec91b2fdc7e9715264b`](https://github.com/urkud/SardMoreira/tree/2786449df1be8e744079aec91b2fdc7e9715264b). Lean 4.36.0; Mathlib `883bd4ca0e5833c055051316e60e5ee67590ea61`. Target: `dimH_image_le_sardMoreiraBound_of_finrank_le`.

68 source commands in 14 files were removed: 576 lines, 7,237 whole-package LeanLean tokens (43,385 → 36,148; 16.68%), and 82 net compiled records. The emitted project and the complete patched input both passed the kernel tier: build, stock kernel replay, axiom audit, exact target-statement diff, exact source/unknown inventory and generated-family audit. The run took 94 minutes, peaked at 8.86 GiB RSS and used 50 rebuilds. No manual proof edits were made during this run. In closure scope the same R010 patches save 4,865/40,239 tokens (40,239 → 35,374). The experimental 69-command path saves 5,070 closure tokens or 7,442 whole-package tokens; see the [scope reconciliation](../RESULTS.md#sardmoreira-scope-reconciliation).

These removals preserve the selected target, rather than every downstream API. Material intended for Mathlib may be worth keeping. No message, issue or PR was sent upstream.

## Removed commands by file

For each entry, “unreached” means no target reaches the command in the compiled cone and no surviving source command references it after the deletion-set fixpoint. Each listed removal was then accepted by the complete gate. Line numbers refer to the pinned input.

### `SardMoreira/Chart.lean` (1)

- `Moreira2001.chartImplicitData_rightDeriv_apply_ker` (lines 46–52): unreached.

### `SardMoreira/ConstantRank.lean` (1)

- `HasStrictFDerivAt.eventually_apply_toOpenPartialHomeomorphRangeProdKer_symm_eq` (lines 47–136): unreached.

### `SardMoreira/ContDiff.lean` (4)

- `fderiv_curry` (lines 27–30): unreached.
- `ContDiffOn.continuousAt_iteratedFDerivWithin` (lines 35–38): unreached.
- `OpenPartialHomeomorph.injective_fderiv_symm` (lines 174–177): unreached.
- `OpenPartialHomeomorph.iteratedFDeriv_symm_eq_taylorLeftInv` (lines 228–243): unreached.

### `SardMoreira/ContinuousMultilinearMap.lean` (3)

- `ContinuousMultilinearMap.prod_add_prod` (lines 19–22): unreached.
- `ContinuousMultilinearMap.prod_sub_prod` (lines 40–43): unreached.
- `ContinuousMultilinearMap.compContinuousLinearMap_sub` (lines 52–57): unreached.

### `SardMoreira/ImplicitFunction.lean` (15)

- `HasStrictFDerivAt.toOpenPartialHomeomorphProd_apply` (lines 144–146): unreached.
- `HasStrictFDerivAt.toOpenPartialHomeomorphProd_symm_apply_self` (lines 159–162): unreached.
- `HasStrictFDerivAt.apply_apply_toOpenPartialHomeomorphProd_symm` (lines 164–169): unreached.
- `HasStrictFDerivAt.apply_toOpenPartialHomeomorphProd_symm` (lines 171–174): unreached.
- `HasStrictFDerivAt.hasStrictFDerivAt_toOpenPartialHomeomorphProd_symm` (lines 185–193): unreached.
- `HasStrictFDerivAt.hasStrictFDerivAt_comp_toOpenPartialHomeomorphProd_symm` (lines 195–206): unreached.
- `HasStrictFDerivAt.toOpenPartialHomeomorphRangeProdKer_eq_prod` (lines 234–239): unreached.
- `HasStrictFDerivAt.toOpenPartialHomeomorphRangeProdKer_apply` (lines 247–250): unreached.
- `HasStrictFDerivAt.toOpenPartialHomeomorphRangeProdKer_apply_fst` (lines 252–255): unreached.
- `HasStrictFDerivAt.toOpenPartialHomeomorphRangeProdKer_apply_snd` (lines 257–259): unreached.
- `HasStrictFDerivAt.hasStrictFDerivAt_toOpenPartialHomeomorphRangeProdKer` (lines 266–269): unreached.
- `HasStrictFDerivAt.prodEquivOfIsTopCompl_symm_apply_toOpenPartialHomeomorphRangeProdKer_symm` (lines 275–285): unreached.
- `HasStrictFDerivAt.hasStrictFDerivAt_projectionOntoL_toOpenPartialHomeomorphRangeProdKer_symm` (lines 287–296): unreached.
- `HasStrictFDerivAt.toOpenPartialHomeomorphOfFredholmPackage_eq` (lines 343–348): unreached.
- `HasStrictFDerivAt.exists_eq_add_of_ker_eq_bot` (lines 364–400): unreached.

### `SardMoreira/LebesgueDensity.lean` (7)

- `absolutelyContinuous_volumeIoiPow_left` (lines 25–27): unreached.
- `MeasurableEmbedding.quasiMeasurePreserving_iff_comap` (lines 46–56): unreached.
- `MeasureTheory.QuasiMeasurePreserving.subtypeVal_volumeIoiPow` (lines 58–61): unreached.
- `exists_absolutelyContinuous_forall_pos_exists_lt_gt` (lines 97–132): unreached.
- `Metric.biInter_lt_rat_closedBall` (lines 361–364): unreached.
- `MeasurableSet.setOf_tendsto_measure_inter_closedBall_div` (lines 483–496): unreached.
- `Besicovitch.ae_tendsto_measure_sectl_inter_closedBall_div` (lines 498–511): unreached.

### `SardMoreira/LocalEstimates.lean` (2)

- `UniformSpace.Completion.hasFDerivAt_coe` (lines 15–18): unreached.
- `isLittleO_norm_rpow_add_one_of_fderiv_of_density_point_of_apply_eq_zero` (lines 174–183): unreached.

### `SardMoreira/MeasureBallSemicontinuous.lean` (1)

- `continuousWithinAt_Iic_measure_ball` (lines 33–36): unreached.

### `SardMoreira/MeasureNNReal.lean` (1)

- `NNReal.volume_def` (lines 14–14): unreached.

### `SardMoreira/NormedSpace.lean` (5)

- `NNReal.norm_smul` (lines 11–12): unreached.
- `NNReal.nnnorm_smul` (lines 14–15): unreached.
- `NNReal.enorm_smul` (lines 17–18): unreached.
- `NNReal.nndist_smul` (lines 23–24): unreached.
- `NNReal.edist_smul` (lines 26–27): unreached.

### `SardMoreira/OuterMeasureDeriv.lean` (3)

- `MeasureTheory.Measure.outerMeasure_null_of_forall_le_mul_ae_null` (lines 184–223): unreached.
- `MeasureTheory.Measure.outerMeasure_null_of_null_of_forall_exists_le_mul` (lines 225–237): unreached.
- `MeasureTheory.Measure.measure_image_le_mul` (lines 261–279): unreached.

### `SardMoreira/ToMathlib/ImplicitParametric.lean` (6)

- `LinearMap.coprod_def` (lines 53–55): unreached.
- `ImplicitFunctionData.rightDeriv_parametric_apply_ker` (lines 191–199): unreached.
- `ImplicitFunctionData.fst_implicitFunction_parametric_eventuallyEq_fst_snd` (lines 201–210): unreached.
- `ImplicitFunctionData.fst_implicitFunction_parametric_eventuallyEq_fst` (lines 212–220): unreached.
- `ImplicitFunctionData.apply_implicitFunction_parametric_eventuallyEq_fst` (lines 222–230): unreached.
- `ImplicitFunctionData.apply_implicitFunction_parametric_eventuallyEq_const` (lines 232–240): unreached.

### `SardMoreira/Unused.lean` (10)

- `HasFDerivWithinAt.of_local_leftInverse` (lines 12–36): unreached.
- `ContinuousLinearEquiv.map_nhdsWithin_eq` (lines 54–59): unreached.
- `ContinuousLinearEquiv.map_nhdsWithin_preimage_eq` (lines 61–66): unreached.
- `UniqueDiffOn.frequently_smallSets` (lines 97–101): unreached.
- `iteratedFDeriv_apply_congr_order` (lines 103–107): unreached.
- `iteratedFDerivWithin_comp_of_eventually` (lines 109–130): unreached.
- `OrderedFinpartition.length_eq_one_iff` (lines 163–175): unreached.
- `OrderedFinpartition.length_eq_one_iff_exists` (lines 177–180): unreached.
- `OrderedFinpartition.partSize_eq_iff_length_eq_one` (lines 182–196): unreached.
- `OrderedFinpartition.partSize_eq_iff_eq_single` (lines 198–204): unreached.

### `SardMoreira/UpperLowerSemicontinuous.lean` (9)

- `Topology.continuousWithinAt_toLower_comp_iff` (lines 14–16): unreached.
- `Topology.continuousWithinAt_toUpper_comp_iff` (lines 18–20): unreached.
- `Topology.continuousAt_toLower_comp_iff` (lines 22–24): unreached.
- `Topology.continuousAt_toUpper_comp_iff` (lines 26–28): unreached.
- `Topology.continuousOn_toLower_comp_iff` (lines 30–32): unreached.
- `Topology.continuousOn_toUpper_comp_iff` (lines 34–36): unreached.
- `Topology.continuous_toLower_comp_iff` (lines 38–39): unreached.
- `Topology.continuous_toUpper_comp_iff` (lines 41–42): unreached.
- `LowerSemicontinuousOn.exists_isMinOn'` (lines 47–51): unreached.

## The historical 211-name list

44 of the 68 accepted source names occur in the [December 2025 attachment](https://leanprover.zulipchat.com/user_uploads/3121/WbXw40UCuQKWphvskVN16Iw8/unused.txt); 24 are new to it. Of the historical 211 names, 112 occur in this commit’s root-package compiled records and 99 do not; a missing root record may have moved to Mathlib. Of those 112, 44 were removed here and 68 were retained by the current analysis. The old script follows compiled constants, whereas this run also checks surviving source references and retention rules. Different commits and counting units make this an overlap comparison, not a precision or recall score. [Exact name sets](SardMoreira.211-comparison.json).

## Apply or reproduce

The [R010 evidence bundle](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R010-evidence.tar.gz) contains the two directory patches and their receipts. From a clean checkout of the commit above, apply the complete series. Set `bundle` to the extracted evidence bundle, then run these commands from the SardMoreira checkout:

```sh
bundle=/work/evidence/R010
git apply --check "$bundle/patches/0001-SardMoreira.patch" "$bundle/patches/0002-SardMoreira-ToMathlib.patch"
git apply "$bundle/patches/0001-SardMoreira.patch" "$bundle/patches/0002-SardMoreira-ToMathlib.patch"
lake exe cache get
lake build
```

Each patch applies individually to the input commit; the gate claim covers the complete series, not arbitrary subsets. The first changes 13 files under `SardMoreira`; the second changes `SardMoreira/ToMathlib/ImplicitParametric.lean`. Review one change with the maintainer before proposing further upstream changes.

```sh
proof-reducer trim https://github.com/urkud/SardMoreira.git@2786449df1be8e744079aec91b2fdc7e9715264b \
  --target dimH_image_le_sardMoreiraBound_of_finrank_le \
  --out /work/sard-trimmed --emit-patches /work/sard-patches \
  --keep /work/keep.txt
```

Put fully qualified declaration names in `keep.txt`, one per line; their compiled dependencies are protected too. Omit `--keep` to reproduce the measured selection. Use `proof-reducer report` with the same target for a read-only review.

[Accepted names and counts](SardMoreira.accepted.json) · [Full run and earlier budget failure](sardmoreira-details.md).

## Current internal-only diagnostic (13 December 2026)

At the same commit and target, `report --fast --only internal` completed in
414.757 seconds (415.830 seconds including outer supervision), with **0 internal
source-command candidates**. The mapped scope contains 178 public lemmas,
34 public definitions and 55 unknown commands; no explicit private command was
mapped. These are counts of authenticated mapped commands, rather than a complete
inventory of every source command or compiler helper in the package.

Input source stayed unchanged. This diagnostic did not build the project, replay
the kernel or produce a patch. There is no new patch series to apply and no
current-policy removal acceptance. Peak aggregate RSS was 8.784 GB and committed
footprint 2.784 GB (decimal). The earlier executor lock failure and original
one-hour clock were retained. [Current report evidence](../evidence/unattended-C3-SardMoreira-internal-report.json).
