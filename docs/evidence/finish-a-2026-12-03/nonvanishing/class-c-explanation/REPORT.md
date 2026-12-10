# nonvanishing: class C dependency explanation

Canonical class C: 4057 commands. Live: 4052. Previously removed: 5; those ledger rows are explicitly historical, not currently retained declarations.

Direct/ultimate rule buckets overlap and are not additive. Lexical edges are possible bindings, not resolved constant uses. Conditional generation guards are not literal source references. Relaxation counts preserve the cone and account for candidate referrers own surviving references; no proof validity is inferred.

Every C command and every actual surviving source referrer are listed in `class-c-ledger.json.gz`. Its `referrers` dictionary gives names, source ranges and why each command survives. Per-command edge indices resolve against the SHA-bound frozen graph, including exact source locations, `.ilean` vs lexical evidence and parser roles. Non-command guards have their own entries; conditional generated-family dependencies are labeled separately.

| Direct surviving reason (overlapping) | C commands | C lines | C tokens |
|---|---:|---:|---:|
| generated_helper_guard | 54 | 913 | 15432 |
| generated_helper_of_cone_command | 91 | 1261 | 17731 |
| in_cone | 1671 | 29694 | 453334 |
| instance | 12 | 63 | 883 |
| other:class_A_not_accepted | 43 | 552 | 9253 |
| other:class_B_hint_removal_not_accepted | 74 | 614 | 8386 |
| other:class_C_dependency | 3185 | 59084 | 905111 |
| syntax_attribute_scoped_initialize | 466 | 4290 | 63716 |
| unmapped_source_position | 19 | 188 | 2162 |

## Relaxing one rule at a time

All other policies, cone constants and the target gate stay fixed. Syntax/instance/ordinary relaxation first makes non-cone referrers eligible, then computes the removal fixpoint with their own reference edges. They are not simply assumed deleted. Any still-withdrawn A commands remain anchors except in the named withdrawn-A row. The proof-hint row assumes all parser-authorized B hint removals succeed; it is hypothetical, whereas the actual B search accepted zero. Unmapped-position, lexical and generation rows instead remove only the named conservative guard edges; those are analytic upper possibilities, not established safe edits. No cone-owning generated helper may be deleted: its cone constant remains mandatory. The optimistic anchor-vanish column is an additional upper bound, not the primary result.

| Rule relaxed alone | Referrers made eligible | Live C → A | Lines | Tokens | If every rule anchor vanished (upper bound) |
|---|---:|---:|---:|---:|---:|
| syntax_attribute_scoped_initialize | 3781 | 188 | 2844 | 43114 | 261 |
| instance | 17 | 3 | 4 | 59 | 3 |
| unmapped_command | 0 | 0 | 0 | 0 | 0 |
| generated_helper_of_cone_command | 0 | 0 | 0 | 0 | 0 |
| generated_helper_guard | 0 | 3124 | 59942 | 912823 | 3124 |
| unmapped_source_position | 0 | 0 | 0 | 0 | 0 |
| unresolved_lexical_backstop | 0 | 211 | 4129 | 59871 | 211 |
| unproposed_ordinary_command | 0 | 0 | 0 | 0 | 0 |
| withdrawn_class_A | 87 | 0 | 0 | 0 | 0 |
| proof_hint_retention | 0 | 12 | 182 | 2182 | 12 |

## Top 20 surviving referrers by direct class C lines

Distinct live C commands per referrer; lines count each target once. This measures direct graph support, not exclusive necessity. Resolved, lexical-possible and conditional-generated columns expose the evidence quality. Their target sets can overlap.

| Referrer | Why survives | C commands | C lines | Resolved lines | Lexical-possible lines | Conditional-generated lines |
|---|---|---:|---:|---:|---:|---:|
| `OAI.InitialMeanSquare.HasInitialCanonicalDensityAtRadius.retained_source` | other:class_C_dependency | 51 | 540 | 430 | 110 | 0 |
| `OAI.InitialMeanSquare.HasInitialCanonicalDensity.retained_source` | other:class_C_dependency | 49 | 508 | 398 | 110 | 0 |
| `OAI.FourierBridge.logProfile` | other:class_C_dependency | 12 | 481 | 0 | 0 | 481 |
| `OAI.SecondPassArithmetic.globalFirstPooledRow` | other:class_C_dependency | 13 | 458 | 4 | 31 | 423 |
| `OAI.InitialMeanSquare.HasInitialCanonicalDensityAtRadius.nonzero_source_bound` | other:class_C_dependency | 35 | 444 | 345 | 99 | 0 |
| `OAI.FirstPassCubeLabels.threeGaussRowFactor` | in_cone | 12 | 444 | 0 | 64 | 380 |
| `_private.OAI.NumberTheory.DirichletL.Arithmetic.EisensteinIdeals.0.OAI.ActualEisensteinSieve.localQuadratic` | other:class_C_dependency | 27 | 439 | 0 | 0 | 439 |
| `OAI.CanonicalRowCompletion.ActualFiber.reflectedFiber_branch_exact` | other:class_C_dependency | 54 | 423 | 322 | 108 | 0 |
| `OAI.FirstPassCubeLabels.idealPairReindex` | other:class_C_dependency | 10 | 390 | 0 | 4 | 386 |
| `OAI.InitialMeanSquare.HasInitialCanonicalDensityAtRadius.retained_density` | other:class_C_dependency | 45 | 387 | 318 | 69 | 0 |
| `OAI.InitialMeanSquare.HasInitialCanonicalDensity.retained_density` | other:class_C_dependency | 45 | 385 | 316 | 69 | 0 |
| `OAI.FirstPassCubeLabels.cubeMinusCoefficient` | in_cone | 10 | 379 | 0 | 64 | 315 |
| `OAI.FirstPassCubeLabels.cubePlusCoefficient` | in_cone | 10 | 379 | 0 | 64 | 315 |
| `OAI.InitialMeanSquare.outside_mean_square_of_canonical_density_at_radius` | other:class_C_dependency | 25 | 373 | 277 | 96 | 0 |
| `OAI.SecondPassArithmetic.reopenedCanonicalRow_polynomial_step` | other:class_C_dependency | 26 | 370 | 258 | 112 | 0 |
| `OAI.SecondPassArithmetic.padded_orientedTwoPassage_quantitative` | other:class_C_dependency | 20 | 365 | 262 | 103 | 0 |
| `OAI.FirstPassCubeLabels.actualFirstKernel` | in_cone | 11 | 365 | 0 | 93 | 272 |
| `OAI.SecondPassIntegration.densityChildEnergy` | syntax_attribute_scoped_initialize | 9 | 360 | 2 | 79 | 279 |
| `OAI.CompactMellinBridge.baseChange_outsideCompact_zero_free` | other:class_C_dependency | 17 | 359 | 314 | 45 | 0 |
| `OAI.SecondPassArithmetic.secondSquarefreeLogTargets` | other:class_C_dependency | 13 | 358 | 17 | 34 | 307 |

Full command IDs and ranges: `summary.json`. No source was changed and no Lean/Lake child was started by this analysis.
