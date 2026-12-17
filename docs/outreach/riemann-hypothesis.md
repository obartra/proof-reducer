# Community riemann-hypothesis: report-only preparation

Current main observed on 16 December 2026 is [8207e111](https://github.com/leanprover-community/riemann-hypothesis/tree/8207e11145796f46ac455fa38d5c29c95eb683ea), using Lean 4.37.0-rc1. This is a fresh current-main checkout, not a resumption of the retired archive. The [earlier setup report](riemann-hypothesis-historical-2026-12-13.md) and its failures remain historical.

The pinned README, AGENTS, GUIDE and cache guidance were read. The project prioritizes readable mathematical steps, reuse of library results and focused changes. This experiment claims no curated task and makes no source edits or upstream contact. Os handles any posting. A report relative to selected theorem targets cannot decide which supporting lemmas a readable mathematical library should retain.

The five README targets are `riemannHypothesis`, `riemannZeta_eq_zero_re`, `LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`, and `LFunction_eq_zero_re_of_isPrimitive`. The planned sequence is the README's cache command, then build, then an opt-in root-analysis fast report. No trim, patch, Comparator or kernel acceptance is claimed for this experiment. Any eventual report candidates will remain unverified.

Exact SDK registration and version verification succeeded. The first cache command materialized pinned dependencies, then stopped because its unversioned Python command resolved to the older system interpreter. A general environment correction selects the supported Python command directory and verifies it before invoking the unchanged cache command. The corrected attempt retained the original time budget, storage origin and prior failure evidence. Cache restoration and the README build completed; the diagnostic report completed in 378.224 seconds at 9.882 GB peak RSS and 4.871 GB committed footprint (decimal). These are single observations, not a speed comparison.

The cache is anonymous and requires no credentials. This experiment uses no upstream CI, packages, settings changes or messages. A generated candidate list is a local diagnostic for human review, not a deletion recommendation or patch offer.

## Diagnostic result

The report proposes 59 source commands with 59 named declarations: 53 public lemma/theorem commands and six public definition commands, with zero internal candidates. These are not accepted removals or measured savings. [Exact candidates and evidence](../evidence/unattended-takeover-community-RH-report.json).

One candidate is `main` in `scripts/Cache.lean`, a command-line entry point outside the five theorem dependency cones. Keep it for normal cache use: target-relative absence does not establish that an operational entry point is expendable. The other 58 candidates are in Lean proof source. No candidate was deleted or sent through a removal gate.

- `scripts/Cache.lean`: 1 unverified command.
- `src/Lib/Adelic/Hecke/Basic.lean`: 1 unverified command.
- `src/Lib/Adelic/TraceFormula/FibreIntegral.lean`: 1 unverified command.
- `src/Lib/Adelic/Witt/WittTheorem.lean`: 1 unverified command.
- `src/Lib/CM/Integrality/LogTheta.lean`: 1 unverified command.
- `src/Lib/ClassField/GaloisCohomology/ClassCounts.lean`: 8 unverified commands.
- `src/Lib/ClassField/GaloisCohomology/Cohomology.lean`: 8 unverified commands.
- `src/Lib/ClassField/GreenbergWiles/RelationClasses.lean`: 1 unverified command.
- `src/Lib/ClassField/GreenbergWiles/SelmerClasses.lean`: 2 unverified commands.
- `src/Lib/ClassField/Places/AbsoluteValues.lean`: 6 unverified commands.
- `src/Lib/General/Algebra/FittingIdealsAndLengths.lean`: 1 unverified command.
- `src/Lib/General/Algebra/MultivariatePolynomials.lean`: 1 unverified command.
- `src/Lib/General/Groups/ProfiniteCharacters.lean`: 1 unverified command.
- `src/Lib/General/NumberTheory/CMFields.lean`: 1 unverified command.
- `src/Lib/General/NumberTheory/FrobeniusOrbits.lean`: 1 unverified command.
- `src/Lib/General/NumberTheory/GaussValuation.lean`: 6 unverified commands.
- `src/Lib/LocalGL/Green/CuspidalFunctions.lean`: 1 unverified command.
- `src/Lib/LocalGL/Green/HallAlgebra.lean`: 1 unverified command.
- `src/Lib/PadicHodge/Kisin/Modules.lean`: 1 unverified command.
- `src/New/Congruences/Selmer/TiedClasses.lean`: 11 unverified commands.
- `src/New/Reduction/Data/FieldsAndPlaces.lean`: 2 unverified commands.
- `src/New/Reduction/Lattices/Colength.lean`: 1 unverified command.
- `src/New/UpperBound/ElementaryDivisors/TwistingData.lean`: 1 unverified command.
