# Cone accounting

root-package compiled declaration records (module, Lean name); repeated copies counted

Closure: 52,554; target cone within the closure: 26,773.
Outside cone and kept: 25,779 (49.05%).

Reasons are exclusive and follow planner precedence: shared ownership, module inventory availability/agreement, then command syntax.
An ownership mismatch can mask an instance/attribute reason; zero in a later bucket does not mean the syntax is absent.
Uninspected modules are explicitly counted under other; no syntax category is guessed.

| Bucket | Declaration records |
|---|---:|
| removed | 2 |
| instance | 0 |
| decorated_or_attribute_referenced | 0 |
| syntax_scoped_initialize | 0 |
| generated_family_or_ownership_mismatch | 530 |
| whole_module_import_rule | 0 |
| other | 25,249 |

Protects imported files, including empty files; does not itself protect declaration spans.

## removed

2 records. Ten examples, or all available when fewer:

- `OAI.SevenEighths.ProbeFinalAssemblyUnconditional.dirichlet_nonzero` — `OAI.NumberTheory.DirichletL.Detector.FinalAssemblyUnconditional`; outside target cone; deletion passed the unchanged gate
- `OAI.DirichletCharacter.LFunction_ne_zero_of_seven_eighths_lt_re` — `OAI.NumberTheory.DirichletL.Nonvanishing`; outside target cone; deletion passed the unchanged gate

Reason totals: {"outside target cone; deletion passed the unchanged gate": 2}

## instance

0 records. Ten examples, or all available when fewer:

None.

Reason totals: {}

## decorated_or_attribute_referenced

0 records. Ten examples, or all available when fewer:

None.

Reason totals: {}

## syntax_scoped_initialize

0 records. Ten examples, or all available when fewer:

None.

Reason totals: {}

## generated_family_or_ownership_mismatch

530 records. Ten examples, or all available when fewer:

- `OAI.ShortDraftLocal.sextic_fourier_theta_row` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraftLocal.sextic_character_quadratic._simp_1_3` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraft.eisenstein_mul_conj` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraft.two_poisson_charge` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraft.two_poisson_cost_identity._simp_1_5` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraft.DirichletTarget._proof_1` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraft.dirichletTarget_iff_open_strip.match_1_1` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraftLocal.sextic_character_exponent._simp_1_4` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraft.two_poisson_scale_substitution._simp_1_6` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree
- `OAI.ShortDraftLocal.sextic_character_exponent._simp_1_6` — `OAI.NumberTheory.DirichletL.Arithmetic.EisensteinCoordinates`; module source inventory and compiled ownership disagree

Reason totals: {"module source inventory and compiled ownership disagree": 267, "shared generated declaration across compiled modules": 263}

## whole_module_import_rule

0 records. Ten examples, or all available when fewer:

None.

Reason totals: {}

## other

25,249 records. Ten examples, or all available when fewer:

- `OAI.FirstPassCubeLabels.jLabel.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.FirstPassCubeLabels.b0Label.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.FirstPassCubeLabels.retained.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.QuadraticInitialBound.quadraticSymbol.congr_simp` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.FirstPassCubeLabels.dilationLabel.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.FirstPassCubeLabels.j2Label.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.FirstPassCubeLabels.aLabel.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.QuadraticInitialBound.quadraticSymbol.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.FirstPassCubeLabels.b0Exponent.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed
- `OAI.FirstPassCubeLabels.bit.eq_1` — `OAI.NumberTheory.DirichletL.Arithmetic.SquarefreeDivisors`; declaration module limit reached; no edit proposed

Reason totals: {"declaration module limit reached; no edit proposed": 25249}
