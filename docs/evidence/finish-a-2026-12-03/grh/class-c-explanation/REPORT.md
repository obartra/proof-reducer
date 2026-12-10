# grh: class C dependency explanation

Canonical class C: 252 commands. Live: 252. Previously removed: 0; those ledger rows are explicitly historical, not currently retained declarations.

Direct/ultimate rule buckets overlap and are not additive. Lexical edges are possible bindings, not resolved constant uses. Conditional generation guards are not literal source references. Relaxation counts preserve the cone and account for candidate referrers own surviving references; no proof validity is inferred.

Every C command and every actual surviving source referrer are listed in `class-c-ledger.json.gz`. Its `referrers` dictionary gives names, source ranges and why each command survives. Per-command edge indices resolve against the SHA-bound frozen graph, including exact source locations, `.ilean` vs lexical evidence and parser roles. Non-command guards have their own entries; conditional generated-family dependencies are labeled separately.

| Direct surviving reason (overlapping) | C commands | C lines | C tokens |
|---|---:|---:|---:|
| generated_helper_guard | 62 | 610 | 8722 |
| in_cone | 208 | 1614 | 23703 |
| other:class_C_dependency | 63 | 635 | 9170 |
| syntax_attribute_scoped_initialize | 5 | 34 | 557 |

## Relaxing one rule at a time

All other policies, cone constants and the target gate stay fixed. Syntax/instance/ordinary relaxation first makes non-cone referrers eligible, then computes the removal fixpoint with their own reference edges. They are not simply assumed deleted. Any still-withdrawn A commands remain anchors except in the named withdrawn-A row. The proof-hint row assumes all parser-authorized B hint removals succeed; it is hypothetical, whereas the actual B search accepted zero. Unmapped-position, lexical and generation rows instead remove only the named conservative guard edges; those are analytic upper possibilities, not established safe edits. No cone-owning generated helper may be deleted: its cone constant remains mandatory. The optimistic anchor-vanish column is an additional upper bound, not the primary result.

| Rule relaxed alone | Referrers made eligible | Live C → A | Lines | Tokens | If every rule anchor vanished (upper bound) |
|---|---:|---:|---:|---:|---:|
| syntax_attribute_scoped_initialize | 109 | 0 | 0 | 0 | 0 |
| instance | 18 | 0 | 0 | 0 | 0 |
| unmapped_command | 0 | 0 | 0 | 0 | 0 |
| generated_helper_of_cone_command | 0 | 0 | 0 | 0 | 0 |
| generated_helper_guard | 0 | 177 | 1711 | 24874 | 177 |
| unmapped_source_position | 0 | 0 | 0 | 0 | 0 |
| unresolved_lexical_backstop | 0 | 6 | 27 | 464 | 6 |
| unproposed_ordinary_command | 0 | 0 | 0 | 0 | 0 |
| withdrawn_class_A | 0 | 0 | 0 | 0 | 0 |
| proof_hint_retention | 0 | 0 | 0 | 0 | 0 |

## Top 20 surviving referrers by direct class C lines

Distinct live C commands per referrer; lines count each target once. This measures direct graph support, not exclusive necessity. Resolved, lexical-possible and conditional-generated columns expose the evidence quality. Their target sets can overlap.

| Referrer | Why survives | C commands | C lines | Resolved lines | Lexical-possible lines | Conditional-generated lines |
|---|---|---:|---:|---:|---:|---:|
| `New.firstColumnExponent` | in_cone | 4 | 76 | 0 | 0 | 76 |
| `New.multinomialMonomial` | other:class_C_dependency | 2 | 68 | 0 | 0 | 68 |
| `New.preimageLattice` | in_cone | 3 | 67 | 0 | 0 | 67 |
| `New.Filling.linkVectors` | in_cone | 5 | 65 | 0 | 0 | 65 |
| `New.Grading.powerCoeff` | in_cone | 3 | 57 | 0 | 0 | 57 |
| `New.Selmer.normalisedJumps` | in_cone | 2 | 57 | 0 | 0 | 57 |
| `New.Selmer.polyChar` | in_cone | 1 | 55 | 0 | 0 | 55 |
| `New.Selmer.rowValue` | in_cone | 1 | 55 | 0 | 0 | 55 |
| `New.Selmer.tieIdeal` | in_cone | 1 | 55 | 0 | 0 | 55 |
| `New.Data.unitSphereMass` | in_cone | 3 | 50 | 0 | 0 | 50 |
| `New.toPoly_mem_span_multinomialMonomial_iff` | other:class_C_dependency | 3 | 47 | 47 | 0 | 0 |
| `New.Filling.classLatticeX₀` | in_cone | 2 | 47 | 0 | 0 | 47 |
| `New.Grading.stringPower` | in_cone | 4 | 43 | 0 | 0 | 43 |
| `New.Parameters.galOfPlaceInt` | in_cone | 1 | 42 | 0 | 0 | 42 |
| `New.Parameters.frobElem` | in_cone | 1 | 42 | 0 | 0 | 42 |
| `New.Floors.RealPlaceSizes.complexData` | in_cone | 2 | 40 | 0 | 0 | 40 |
| `New.Floors.FloorGroups.existsUnique_prod_of_mem_besselU` | other:class_C_dependency | 1 | 38 | 38 | 0 | 0 |
| `New.maxCompact` | in_cone | 1 | 37 | 0 | 0 | 37 |
| `New.Space.Splitting.ActsOnFrame` | in_cone | 1 | 37 | 0 | 0 | 37 |
| `New.HeckeChar.exists_baseChange_iff` | other:class_C_dependency | 2 | 35 | 35 | 0 | 0 |

Full command IDs and ranges: `summary.json`. No source was changed and no Lean/Lake child was started by this analysis.
