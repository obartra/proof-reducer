# Reference positions, canonical v8 graphs

Counts are producer/consumer edges, not unique commands or references. Possible lexical bindings are a conservative safety backstop, not confirmed Lean name resolution. Generated environment edges describe possible source creators or SHA-bound inventory failures.

| Project | Binding evidence | Term | Safe tactic hint | Attribute | Other / unresolved |
|---|---|---:|---:|---:|---:|
| grh | ilean | 174 | 162 | 0 | 80 |
| grh | possible_lexical | 11 | 2 | 0 | 15 |
| grh | compiled_environment | 0 | 0 | 0 | 315 |

## grh: ten examples per reference position

### term (174 .ilean edges)

- `eval_apply` at `src/Lib/Adelic/TraceFormula/FibreIntegral.lean:222` — non-hint value/proof term; producer command 1103, consumer command 1118.
- `asAlgebraHom_sphericalMeanElement` at `src/Lib/Adelic/TraceFormula/LevelCut.lean:232` — non-hint value/proof term; producer command 1318, consumer command 1202.
- `constantCoeff_seriesToCp` at `src/Lib/CM/FormalGroup/FormalParameter.lean:201` — non-hint value/proof term; producer command 2006, consumer command 1975.
- `constantCoeff_seriesToCp` at `src/Lib/CM/FormalGroup/FormalParameter.lean:264` — non-hint value/proof term; producer command 2006, consumer command 1976.
- `constantCoeff_seriesToCp` at `src/Lib/CM/FormalGroup/IntegralParameter.lean:206` — non-hint value/proof term; producer command 2006, consumer command 2022.
- `constantCoeff_seriesToCp` at `src/Lib/CM/FormalGroup/IntegralParameter.lean:224` — non-hint value/proof term; producer command 2006, consumer command 2023.
- `constantCoeff_seriesToCp` at `src/Lib/CM/FormalGroup/IntegralParameter.lean:238` — non-hint value/proof term; producer command 2006, consumer command 2024.
- `constantCoeff_seriesToCp` at `src/Lib/CM/FormalGroup/IntegralParameter.lean:602` — non-hint value/proof term; producer command 2006, consumer command 2051.
- `conjugateBy` at `src/Lib/ClassField/HeckeCharacter/AlgebraicValues.lean:195` — declaration signature; producer command 2970, consumer command 2971.
- `conjugateBy` at `src/Lib/ClassField/HeckeCharacter/AlgebraicValues.lean:199` — declaration signature; producer command 2970, consumer command 2972.

### tactic_hint (162 .ilean edges)

- `card_classAut_mul_mul` at `src/Lib/Adelic/Hecke/Basic.lean:159` — rw; producer command 673, consumer command 674.
- `eval_apply` at `src/Lib/Adelic/TraceFormula/FibreIntegral.lean:221` — simp only; producer command 1103, consumer command 1118.
- `setIndicator_apply` at `src/Lib/Adelic/TraceFormula/FibreIntegral.lean:172` — simp; producer command 1112, consumer command 1115.
- `offPlace_apply` at `src/Lib/Adelic/TraceFormula/LevelCut.lean:81` — simp; producer command 1345, consumer command 1187.
- `offPlace_apply` at `src/Lib/Adelic/TraceFormula/OffPlace.lean:56` — simp; producer command 1345, consumer command 1346.
- `offPlace_apply` at `src/Lib/Adelic/TraceFormula/OffPlace.lean:86` — simp; producer command 1345, consumer command 1347.
- `geometricSide_apply` at `src/Lib/Adelic/TraceFormula/OrbitalUnfolding.lean:353` — simp only; producer command 1391, consumer command 1369.
- `geometricSide_apply` at `src/Lib/Adelic/TraceFormula/ReduciblePolynomials.lean:146` — simp only; producer command 1391, consumer command 1392.
- `geometricSide_apply` at `src/Lib/Adelic/TraceFormula/ReduciblePolynomials.lean:200` — simp only; producer command 1391, consumer command 1394.
- `geometricSide_apply` at `src/Lib/Adelic/TraceFormula/ReduciblePolynomials.lean:219` — simp; producer command 1391, consumer command 1395.

### attribute (0 .ilean edges)

No resolved eligible references in this position.

### other (80 .ilean edges)

- `coe_cutInclusion_meanAt_apply` at `src/Lib/Adelic/TraceFormula/LevelCut.lean:334` — source command grammar parse failed; producer command 1206, consumer command 1210.
- `card_eq_of_perp_subset` at `src/Lib/Adelic/Witt/IwasawaDecomposition.lean:291` — source command grammar parse failed; producer command 1689, consumer command 1690.
- `constantCoeff_seriesToCp` at `src/Lib/CM/FormalGroup/IntegralParameter.lean:119` — tactic argument outside supported safe hint grammar: simp; producer command 2006, consumer command 2014.
- `reprBy_map_down` at `src/Lib/Cohomology/Etale/Basic.lean:442` — source command grammar parse failed; producer command 3646, consumer command 3647.
- `cocycleClass_apply` at `src/Lib/Cohomology/Etale/BijectiveComparisons.lean:289` — source command grammar parse failed; producer command 3737, consumer command 3739.
- `universalClass_succ` at `src/Lib/Cohomology/Etale/BijectiveComparisons.lean:284` — source command grammar parse failed; producer command 3735, consumer command 3739.
- `universalClass_zero` at `src/Lib/Cohomology/Etale/BijectiveComparisons.lean:272` — source command grammar parse failed; producer command 3734, consumer command 3739.
- `H.mapHom_apply` at `src/Lib/Cohomology/Etale/DenseSubfunctors.lean:274` — source command grammar parse failed; producer command 3796, consumer command 3797.
- `π_map` at `src/Lib/Cohomology/Hodge/FixedPointFormula.lean:1039` — source command grammar parse failed; producer command 3913, consumer command 4031.
- `cocycleClass_apply` at `src/Lib/Cohomology/Hodge/GrothendieckSymbol.lean:494` — source command grammar parse failed; producer command 3737, consumer command 4057.

| nonvanishing | ilean | 10,626 | 1,677 | 0 | 6,364 |
| nonvanishing | possible_lexical | 144,364 | 8,410 | 0 | 182,655 |
| nonvanishing | compiled_environment | 0 | 0 | 0 | 3,980 |

## nonvanishing: ten examples per reference position

### term (10,626 .ilean edges)

- `DirichletTarget` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:265` — declaration signature; producer command 10, consumer command 12.
- `dirichlet_target_of_one_le_re` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:277` — non-hint value/proof term; producer command 11, consumer command 12.
- `eisensteinConj` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:222` — declaration signature; producer command 3, consumer command 6.
- `eisensteinConj` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:228` — declaration signature; producer command 3, consumer command 7.
- `finite_row_extraction` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:338` — non-hint value/proof term; producer command 15, consumer command 16.
- `zero_free_of_analytic_identity` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:393` — non-hint value/proof term; producer command 19, consumer command 20.
- `square_le_two_squares` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:319` — non-hint value/proof term; producer command 14, consumer command 15.
- `ShortDraftLocal.sextic_fourier_theta_row` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinEmbedding.lean:499` — non-hint value/proof term; producer command 37, consumer command 87.
- `coordinateSubring_eq` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinEmbedding.lean:303` — non-hint value/proof term; producer command 74, consumer command 75.
- `ringOfIntegersEquivCoordinateSubring` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinEmbedding.lean:303` — non-hint value/proof term; producer command 67, consumer command 75.

### tactic_hint (1,677 .ilean edges)

- `eisensteinConj` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:224` — dsimp; producer command 3, consumer command 6.
- `eisensteinConj` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:230` — dsimp; producer command 3, consumer command 7.
- `sextic_inversion_gaussSum` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:603` — rw; producer command 30, consumer command 31.
- `sextic_inversion_sum` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:596` — rw; producer command 29, consumer command 30.
- `sextic_local_row` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinCoordinates.lean:734` — rw; producer command 31, consumer command 37.
- `correctedAssociatesHom` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:484` — simp; producer command 139, consumer command 145.
- `correctedIdealHom` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:484` — simp; producer command 144, consumer command 145.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:311` — simp; producer command 130, consumer command 131.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:312` — simp; producer command 130, consumer command 131.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:323` — simp; producer command 130, consumer command 132.

### attribute (0 .ilean edges)

No resolved eligible references in this position.

### other (6,364 .ilean edges)

- `correctedAssociatesHom` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:472` — parsed position outside declaration term/hint; producer command 139, consumer command 144.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:349` — parsed position outside declaration term/hint; producer command 130, consumer command 135.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:431` — parsed position outside declaration term/hint; producer command 130, consumer command 139.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:437` — parsed position outside declaration term/hint; producer command 130, consumer command 139.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:443` — parsed position outside declaration term/hint; producer command 130, consumer command 139.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:444` — parsed position outside declaration term/hint; producer command 130, consumer command 139.
- `correctedQuadraticProduct` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:444` — parsed position outside declaration term/hint; producer command 130, consumer command 139.
- `correctedQuadraticProduct_mul` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:351` — parsed position outside declaration term/hint; producer command 134, consumer command 135.
- `correctedQuadraticProduct_mul` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:434` — parsed position outside declaration term/hint; producer command 134, consumer command 139.
- `correctedQuadraticProduct_mul` at `OAI/NumberTheory/DirichletL/Arithmetic/EisensteinIdeals.lean:445` — parsed position outside declaration term/hint; producer command 134, consumer command 139.
