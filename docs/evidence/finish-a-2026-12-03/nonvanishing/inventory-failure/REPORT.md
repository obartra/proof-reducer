# Nonvanishing all-A inventory failure

The all-2,189 candidate built all2,899 affected modules. Exact compiled inventory failed:25 modules,20 extra and17 missing generated records. Full kernel gate was not reached; no new result was published. This exposes a compiled-state gap in syntactic class A. The unchanged inventory check remains mandatory.

The failure does not identify individual necessary commands. Conservative recovery retains attempted commands in all implicated module groups, then closes source dependencies:72 direct group commands and15 dependencies,87 retained total;2,102 proposed again. Every group and record difference is in the compressed source context.

One real compiler rebuild took5,824.1108s including inventory; the next bisection slot refused admission (32,864,591,872 B free versus43,025,476,409 B required). The overall attempt took5,987.8677s; owned peak RSS17,302,667,264 B; observed minimum host free29,376,880,640 B. Fallback reconstruction passed.

| Module | A commands attempted there | Generated-record differences |
|---|---:|---:|
|`OAI.NumberTheory.DirichletL.CubicSieve.DyadicKernel`|2|2|
|`OAI.NumberTheory.DirichletL.CubicSieve.PrincipalDensity`|0|1|
|`OAI.NumberTheory.DirichletL.Descent.FirstChildWindowsPhysical`|1|1|
|`OAI.NumberTheory.DirichletL.Descent.FirstUnequalMovingEnergy`|1|1|
|`OAI.NumberTheory.DirichletL.Descent.FirstUnequalRetainedEnergy`|1|1|
|`OAI.NumberTheory.DirichletL.Descent.FirstWholeMarkedColumns`|1|1|
|`OAI.NumberTheory.DirichletL.Descent.GlobalPriorityFilteredEnergy`|1|1|
|`OAI.NumberTheory.DirichletL.Descent.GlobalPriorityFilteredEnergyUniform`|0|3|
|`OAI.NumberTheory.DirichletL.Descent.GlobalPriorityFilteredStep`|1|3|
|`OAI.NumberTheory.DirichletL.Descent.GlobalPriorityFilteredStepUniform`|0|3|
|`OAI.NumberTheory.DirichletL.Descent.MarkedTails`|4|1|
|`OAI.NumberTheory.DirichletL.Descent.Poisson`|3|1|
|`OAI.NumberTheory.DirichletL.Descent.SecondAllModes`|3|1|
|`OAI.NumberTheory.DirichletL.Descent.SecondFreshMeasure`|1|1|
|`OAI.NumberTheory.DirichletL.Eisenstein.FixedThetaTwists`|13|3|
|`OAI.NumberTheory.DirichletL.Eisenstein.SeedDefects`|7|1|
|`OAI.NumberTheory.DirichletL.Eisenstein.SourceMellinInversion`|2|1|
|`OAI.NumberTheory.DirichletL.Hecke.CharacterAnalytic`|1|1|
|`OAI.NumberTheory.DirichletL.Hecke.DetectorRelativePrime`|1|1|
|`OAI.NumberTheory.DirichletL.Hecke.Origin`|0|1|
|`OAI.NumberTheory.DirichletL.Hecke.Primitive`|0|3|
|`OAI.NumberTheory.DirichletL.Inversion.InitialOverlapIdealFourier`|3|1|
|`OAI.NumberTheory.DirichletL.Mellin.ReflectedKernel`|9|1|
|`OAI.NumberTheory.DirichletL.PrincipalSignalComparison`|8|2|
|`OAI.NumberTheory.DirichletL.QuadraticSieve.AnnularRecursion`|9|1|

Typical differences are lazy `congr_simp` records changing their compiled owner module, newly generated `_proof_*` constants in surviving commands, and renumbered `_simp_*` helpers. These were not Lean elaboration failures. Group retention is a proposed remedy, not a claim that the retry has already passed.

