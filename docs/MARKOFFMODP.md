# MarkoffModP · extract · 14 targets

The extract saves **209,862 tokens (20.36%)** and **24,945 lines** in the target closure. The reduced project and the independently applied patches passed the kernel gate. Both preserved all 14 compiled target statements exactly.

| Scope | Measure | Original | Extract | Saved |
|---|---|---:|---:|---:|
| Target closure | Tokens | 1,030,553 | 820,691 | 209,862 |
| Target closure | Lines | 128,392 | 103,447 | 24,945 |
| Target closure | Compiled declarations | 12,944 | 10,989 | 1,955 |
| Whole package | Tokens | 1,137,016 | 853,107 | 283,909 |
| Whole package | Lines | 144,466 | 109,577 | 34,889 |
| Whole package | Compiled declarations | 15,241 | 12,276 | 2,965 |

The extract accepted 1,783 source commands across 341 files. The whole package here means the sparse MarkoffModP checkout below. No files were removed whole. The closure retained 527 files and the package retained 622. Compiled declaration counts include generated helpers.

## What the extract leaves out

The authors deliberately keep two `Legacy` sections for comparison. In `BGS/Markoff/ExplicitNumerics.lean`, the extract removes ten theorems on the older cutoff and divisor bounds. It retains `explicitStrongApproximationCutoffData` and `explicitStrongApproximationCutoff`. In `BGS/Markoff/ExplicitNumericCertificates.lean`, it removes all twelve comparison theorems, leaving the namespace empty. These comparisons can be useful outside the chosen targets.

### Twenty largest removed theorems by source tokens

| Theorem | Tokens |
|---|---:|
| [`BGS.HasseWeil.frobeniusTwistField_infinityPlace_ramificationIdx_eq_one`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/ExactConstantExtensionFrobeniusTwistInfinityPlaceDescent.lean#L574) | 1,639 |
| [`BGS.HasseWeil.exists_planeCurve_onePointStepanovAuxiliary_of_degree_one`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/PlaneStepanovAuxiliary.lean#L130) | 1,535 |
| [`BGS.HasseWeil.onePointStepanovFirstRestrictionMap_eq_zero_or_principalDivisor_pos_at_finitePlace`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/StepanovSquareVanishing.lean#L180) | 1,530 |
| [`BGS.Markoff.puncturedMarkoffTransitiveAt_of_nonparabolicComplement_pairedMaximalDivisor_frontier`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/Markoff/Assembly/NonparabolicComplementFrontier.lean#L165) | 1,293 |
| [`BGS.HasseWeil.exists_planeCurve_onePointRiemannSpace_progression_lower_bound_irreducible (private)`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/PlaneOnePointRiemannLower.lean#L285) | 1,258 |
| [`BGS.NumberTheory.card_divisors_pred_add_card_divisors_succ_pow_ten_le`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/NumberTheory/JointNeighborDivisorBound.lean#L175) | 1,234 |
| [`BGS.HasseWeil.exists_planeCurve_onePointRiemannSpace_progression_strictLevels_lower_bound`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/PlaneOnePointRiemannLower.lean#L500) | 1,192 |
| [`BGS.Markoff.puncturedMarkoffTransitiveAt_of_maximalDivisor_frontier`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/Markoff/Assembly/MaximalDivisorPuncturedTransitivity.lean#L46) | 1,162 |
| [`BGS.HasseWeil.infinityPlaceGalSmul_eq_of_apply_eq`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/ExactConstantExtensionFrobeniusTwistInfinityPlaceDescent.lean#L297) | 1,120 |
| [`BGS.CorvajaZannier.globalWronskianInequality_of_finiteExtensionWeightedPlacewiseBounds`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/CorvajaZannier/FiniteExtensionPrincipalDivisor.lean#L688) | 1,110 |
| [`BGS.HasseWeil.exists_onePointStepanovBasisAuxiliary_of_degree_le_two`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/OnePointStepanovDegreeTwoAuxiliary.lean#L121) | 1,056 |
| [`BGS.Markoff.exists_exactOrderRootSum_eulerSevenCap_of_not_samePuncturedComponent`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/Markoff/Assembly/ExactOrderEulerSevenComplementObstruction.lean#L39) | 1,051 |
| [`BGS.HasseWeil.planeCurve_affinePoint_card_le_of_regularPlace_degree_one`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/PlaneSquareFieldStepanovCount.lean#L51) | 1,015 |
| [`BGS.Markoff.exists_iterate_with_larger_secondRotationOrder_of_diagonalizedFiber_maximalOrders`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/Markoff/MiddleGame/MaximalDivisorOrderEscape.lean#L23) | 975 |
| [`BGS.Markoff.normalizedRotationCycle_card_parabolicLineAtNegTwo`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/Markoff/Core/ConicParametrization.lean#L1088) | 907 |
| [`BGS.HasseWeil.abs_affinePlaneCurveZeros_card_sub_card_le_eight_mul_bidegree_of_divisibleEvenError`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/PlaneAffineHasseWeilFromEvenError.lean#L166) | 891 |
| [`BGS.irreducible_clearedLinearFractionalSubstitution`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/Algebra/ClearedLinearFractionalSubstitution.lean#L113) | 888 |
| [`BGS.HasseWeil.frobeniusTwistField_fixed_infinityPlace_under_degree_eq_one`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/ExactConstantExtensionFrobeniusTwistInfinityPlaceEquivalence.lean#L54) | 883 |
| [`BGS.HasseWeil.abs_affinePlaneCurveZeros_card_sub_card_le_eight_mul_bidegree_of_evenError`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/HasseWeil/PlaneAffineHasseWeilFromEvenError.lean#L33) | 873 |
| [`BGS.CorvajaZannier.globalWronskianInequality_of_finiteExtensionPlacewiseBounds`](https://github.com/LeanPool/lean-pool/blob/29f0f1ef24a2f179d87623622d46b81804752e74/LeanPool/MarkoffModP/BGS/CorvajaZannier/FiniteExtensionPrincipalDivisor.lean#L950) | 871 |

## Verification and costs

One extract run with Lean 4.36.0 and one worker took 10,827.8 seconds, including 1,265.4 seconds paused. Peak RSS was 13.10 GB. Each row sums ten fresh target-module exports and ten stock `leanchecker --from-export` processes. All 30 replay processes exited successfully.

| Input | Export seconds | Replay seconds | Replay result |
|---|---:|---:|---|
| Original | 183.9 | 914.9 | 10/10 |
| Reduced project | 180.3 | 899.1 | 10/10 |
| Applied patches | 178.5 | 906.8 | 10/10 |

The [25 patches](markoffmodp-extract.tar.gz) reproduce the extract. The archive SHA-256 is `c13c2f8ecd6b008603e1c7fd6e1a882f32890d03efb174fcaafbede2e5d7e26d`.

## Reproduce the extract

Run from proof-reducer revision `86b31ec8eeedb0568a98ff22cedb7f691deec201` with `LEAN_SDK` set to the Lean 4.36.0 toolchain directory. The command lists all 14 targets, including the LeanPool equivalence `BGS.Markoff.strongApproximationAt_iff_markoffReduction_surjective`. The sparse checkout excludes the separate challenge file. The keep file preserves the entry point.

```sh
OUT=$(mktemp -d)
MARKOFF="$OUT/input"
git clone --no-checkout --filter=blob:none https://github.com/LeanPool/lean-pool.git "$MARKOFF"
git -C "$MARKOFF" sparse-checkout set --no-cone '/*' '!/LeanPool/*' '/LeanPool/MarkoffModP.lean' '/LeanPool/MarkoffModP/' '!/LeanPool/MarkoffModP/Challenge.lean'
git -C "$MARKOFF" checkout --detach 29f0f1ef24a2f179d87623622d46b81804752e74
(cd "$MARKOFF" && lake exe cache get)
echo main > "$OUT/keep.txt"
python3 -B -m stage1.v01 trim "$MARKOFF" --out "$OUT/project" --merged --profile extract --timings --jobs 1 --memory-gib 36 --toolchain-dir "$LEAN_SDK" --max-seconds 25200 --baseline-seconds 7200 --max-run-bytes 100000000000 --build-growth-bytes 16000000000 --cache-dir "$OUT/cache" \
  --target BGS.Markoff.eventually_strongApproximationAt \
  --target BGS.Markoff.markoffReduction_surjective_of_concreteExplicitBound \
  --target BGS.Markoff.markoffReduction_surjective_of_concretePreliminaryBound \
  --target BGS.Markoff.reduction_surjective_of_explicitBound \
  --target BGS.Markoff.theoremOneStatement \
  --target BGS.Markoff.theoremTwoStatement \
  --target BGS.Markoff.prime_dvd_puncturedGammaOrbit_ncard \
  --target BGS.NumberTheory.card_divisors_pred_mul_card_divisors_succ_of_odd \
  --target BGS.NumberTheory.card_divisors_pow_twenty_le_weighted_constant_mul_sq \
  --target BGS.NumberTheory.card_divisors_pred_add_card_divisors_succ_pow_twenty_le \
  --target Challenge.markoff_reduction_surjective_of_large_prime \
  --target LeanPool.MarkoffModP.Submission.problem_reduction_surjective_of_explicitBound \
  --target BGS.Markoff.strongApproximationAt_iff_markoffReduction_surjective \
  --target BGS.CorvajaZannier.exists_det_one_frobeniusSubfield_columnMatrix_negativeOrdersPairwiseDistinct_of_perfect_residue --emit-patches "$OUT/patches" --keep "$OUT/keep.txt"
```
