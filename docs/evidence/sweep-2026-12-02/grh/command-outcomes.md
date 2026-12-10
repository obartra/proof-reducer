# grh command outcomes

Every proposal is accounted for below. A failed batch can contain innocent commands; only individually isolated failures establish a command-level blocker. Commands withdrawn at a bound are not claimed necessary. Byte and line spans refer to the retained closed baseline.

| Phase | Outcome | Commands |
|---|---|---:|
| ordinary | withdrawn at search bound; necessity unproved | 395 |
| ordinary | accepted | 11 |
| ordinary | failed diagnostic batch or command; see exact trial | 9 |
| instances | optional phase not attempted within reserve | 18 |

## withdrawn at search bound; necessity unproved

- `New.evalAt_adeleOfLocal_of_notMem` — `src/Lib/Adelic/Adeles/SemilocalProducts.lean:187`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.Space.toAlgForm_eq_toAlgFormFun` — `src/Lib/Adelic/AutomorphicForms/AutomorphicAsAlgebraic.lean:232`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.evalClassReps_apply` — `src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean:93`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.freeLevelEquiv_apply` — `src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean:255`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.freeLevelEquiv_symm_apply` — `src/Lib/Adelic/AutomorphicForms/HeckeEigenforms.lean:263`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.Rows.apply_eq_evalForm` — `src/Lib/Adelic/AutomorphicForms/PAdicGauge.lean:503`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.highestVector_cyclic` — `src/Lib/Adelic/AutomorphicForms/SmoothAlgebraicForms.lean:395`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.card_classAut_mul_mul` — `src/Lib/Adelic/Hecke/Basic.lean:135`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.classSum_eq_finsum_of_rep` — `src/Lib/Adelic/Hecke/Basic.lean:147`: restored/withdrawn by rebuild or wall bound; not proved individually necessary
- `New.TestFunction.eval_apply` — `src/Lib/Adelic/TraceFormula/FibreIntegral.lean:66`: restored/withdrawn by rebuild or wall bound; not proved individually necessary

## accepted

- `New.colengthDvd_span_pow_monomials` — `src/New/UpperBound/Divisibility/ColengthAtLevel.lean:32`: published after unchanged full kernel gate
- `New.FrobeniusCycle.polyAction_map_monomial` — `src/New/UpperBound/ElementaryDivisors/Edges.lean:235`: published after unchanged full kernel gate
- `New.FrobeniusCycle.polyAction_mem_monomialLattice` — `src/New/UpperBound/ElementaryDivisors/Edges.lean:248`: published after unchanged full kernel gate
- `New.FrobeniusCycle.polyAction_mem_dividedPowerLattice` — `src/New/UpperBound/ElementaryDivisors/Edges.lean:265`: published after unchanged full kernel gate
- `New.FrobeniusCycle.depthScaling_mulVec_mem_allEdgesForms` — `src/New/UpperBound/ElementaryDivisors/Edges.lean:406`: published after unchanged full kernel gate
- `New.FrobeniusCycle.elementary_divisors_length` — `src/New/UpperBound/ElementaryDivisors/ElementaryDivisorTheorem.lean:1216`: published after unchanged full kernel gate
- `New.Data.liftKernel_lift_scaling` — `src/New/UpperBound/Objects/CharactersAtLevel.lean:86`: published after unchanged full kernel gate
- `New.Data.liftKernel_lift_sub_scaling` — `src/New/UpperBound/Objects/CharactersAtLevel.lean:97`: published after unchanged full kernel gate
- `New.Data.liftKernel_lift_sub_scaling_eq_zero` — `src/New/UpperBound/Objects/CharactersAtLevel.lean:109`: published after unchanged full kernel gate
- `New.Grading.SpansLattice.mem_lattice_and_stringProj_eq_zero_iff` — `src/New/UpperBound/Seesaw/StandardLines.lean:349`: published after unchanged full kernel gate

## failed diagnostic batch or command; see exact trial

- `New.mul_sum_monomials_apply` — `src/New/UpperBound/Divisibility/ColengthAtLevel.lean:49`: trial 0030: candidate compiled inventory differs from its edit plan: ['New.UpperBound.Divisibility.ColengthAtLevel', 'New.UpperBound.ElementaryDivisors.DefectCount', 'New.UpperBound.ElementaryDivisors.Depth']
- `New.Columns.latticeGL_apply` — `src/New/UpperBound/Divisibility/HeckeEdges.lean:88`: trial 0009: build-modules failed, see 1796227381017132000-build-modules.log; log ${HOME}/stage1-runs/sweep-1202/grh-sweep/evidence/1796227381017132000-build-modules.log

  ```text
  error: src/New/UpperBound/Divisibility/HeckeEdges.lean:166:71: Unknown identifier `latticeGL_apply`
  error: src/New/UpperBound/Divisibility/HeckeEdges.lean:164:45: unsolved goals
  error: src/New/UpperBound/Divisibility/HeckeEdges.lean:526:40: Unknown identifier `latticeGL_apply`
  ```
- `New.FrobeniusCycle.divisorConstant_map` — `src/New/UpperBound/ElementaryDivisors/Depth.lean:680`: trial 0014: build-modules failed, see 1796227799644927000-build-modules.log; log ${HOME}/stage1-runs/sweep-1202/grh-sweep/evidence/1796227799644927000-build-modules.log

  ```text
  error: src/New/UpperBound/ElementaryDivisors/ElementaryDivisorTheorem.lean:908:75: Unknown identifier `divisorConstant_map`
  error: src/New/UpperBound/ElementaryDivisors/ElementaryDivisorTheorem.lean:908:6: Type mismatch: After simplification, term
  error: build failed
  ```
- `New.dividedPowerCoeff` — `src/New/UpperBound/ElementaryDivisors/Edges.lean:146`: trial 0020: build-modules failed, see 1796228029044329000-build-modules.log; log ${HOME}/stage1-runs/sweep-1202/grh-sweep/evidence/1796228029044329000-build-modules.log

  ```text
  error: src/New/UpperBound/ElementaryDivisors/Edges.lean:151:4: Unknown identifier `dividedPowerCoeff`
  error: src/New/UpperBound/ElementaryDivisors/Edges.lean:155:40: failed to prove strict positivity, but it would be possible to prove nonnegativity if desired
  error: src/New/UpperBound/ElementaryDivisors/Edges.lean:171:66: Unknown identifier `dividedPowerCoeff`
  ```
- `New.dividedPowerCoeff_eq_prod_multinomial` — `src/New/UpperBound/ElementaryDivisors/Edges.lean:151`: trial 0021: build-modules failed, see 1796228058538115000-build-modules.log; log ${HOME}/stage1-runs/sweep-1202/grh-sweep/evidence/1796228058538115000-build-modules.log

  ```text
  error: src/New/UpperBound/ElementaryDivisors/Edges.lean:271:59: Unknown identifier `dividedPowerCoeff_eq_prod_multinomial`
  error: src/New/UpperBound/ElementaryDivisors/Edges.lean:270:82: unsolved goals
  error: build failed
  ```
- `New.dividedPowerLattice_le_monomialLattice` — `src/New/UpperBound/ElementaryDivisors/Edges.lean:176`: trial 0023: candidate compiled inventory differs from its edit plan: ['New.UpperBound.ElementaryDivisors.Edges']
- `New.symPowMatrix_mul_multinomial` — `src/New/UpperBound/ElementaryDivisors/Edges.lean:184`: trial 0024: build-modules failed, see 1796228357981483000-build-modules.log; log ${HOME}/stage1-runs/sweep-1202/grh-sweep/evidence/1796228357981483000-build-modules.log

  ```text
  error: src/New/UpperBound/ElementaryDivisors/Edges.lean:262:41: Unknown identifier `symPowMatrix_mul_multinomial`
  error: src/New/UpperBound/ElementaryDivisors/Edges.lean:260:82: unsolved goals
  error: build failed
  ```
- `New.regroup_apply` — `src/New/UpperBound/ElementaryDivisors/ElementaryDivisorTheorem.lean:263`: trial 0012: build-modules failed, see 1796227543507548000-build-modules.log; log ${HOME}/stage1-runs/sweep-1202/grh-sweep/evidence/1796227543507548000-build-modules.log

  ```text
  error: src/New/UpperBound/ElementaryDivisors/ElementaryDivisorTheorem.lean:267:71: Unknown identifier `regroup_apply`
  error: src/New/UpperBound/ElementaryDivisors/ElementaryDivisorTheorem.lean:267:50: unsolved goals
  error: src/New/UpperBound/ElementaryDivisors/ElementaryDivisorTheorem.lean:852:22: Unknown identifier `regroup_apply`
  ```
- `New.Average.tensorOrbit_apply` — `src/New/UpperBound/ElementaryDivisors/InvariantAverage.lean:402`: trial 0027: build-modules failed, see 1796228646666425000-build-modules.log; log ${HOME}/stage1-runs/sweep-1202/grh-sweep/evidence/1796228646666425000-build-modules.log

  ```text
  error: src/New/UpperBound/ElementaryDivisors/InvariantAverage.lean:665:25: Unknown identifier `tensorOrbit_apply`
  error: src/New/UpperBound/ElementaryDivisors/InvariantAverage.lean:665:2: Type mismatch: After simplification, term
  error: build failed
  ```

## optional phase not attempted within reserve

- `New.instCoe𝔸OfPlaceEmbedding` — `src/Lib/Adelic/Adeles/Basic.lean:110`: not enough reserved time for rebuild and full gate
- `New.instCoe𝔸f` — `src/Lib/Adelic/Adeles/Basic.lean:112`: not enough reserved time for rebuild and full gate
- `New.Space.instCoeFunFormForallGComplex` — `src/Lib/Adelic/AutomorphicForms/Basic.lean:235`: not enough reserved time for rebuild and full gate
- `New.LevelPlaces.instCoeFunLevelFormForallGfForallWeylIndexInfinitePlaceComplex` — `src/Lib/Adelic/AutomorphicForms/PAdicGauge.lean:472`: not enough reserved time for rebuild and full gate
- `New.instCoeGfG` — `src/Lib/Adelic/Unitary/Defs.lean:240`: not enough reserved time for rebuild and full gate
- `New.instPolishSpaceGeneralLinearGroup𝔸f` — `src/Lib/Adelic/Unitary/Defs.lean:466`: not enough reserved time for rebuild and full gate
- `New.instStarRingResidueField_lib` — `src/Lib/Adelic/Witt/WittTheorem.lean:73`: not enough reserved time for rebuild and full gate
- `New.DiscreteModule.instCoeSortType` — `src/Lib/ClassField/GaloisCohomology/ContinuousCocycles.lean:517`: not enough reserved time for rebuild and full gate
- `New.Lift.instCoeSortGalLatticeType` — `src/Lib/ClassField/LocalDuality/CrystallineDuality.lean:103`: not enough reserved time for rebuild and full gate
- `New.instCoeOutForallEquivFinRankAtForallForallNat` — `src/Lib/GLn/SchurModule/Basic.lean:256`: not enough reserved time for rebuild and full gate

Full names, family keys, spans, reason and diagnostic excerpts for all proposals: `command-outcomes.json.gz`. Full trial receipts/logs remain in the run directory.
