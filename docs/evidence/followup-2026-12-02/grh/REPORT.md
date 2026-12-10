# Cone accounting

root-package compiled declaration records (module, Lean name); repeated copies counted

Closure: 64,741; target cone within the closure: 49,961.
Outside cone and kept: 14,780 (22.83%).

Reasons are exclusive and follow planner precedence: shared ownership, module inventory availability/agreement, then command syntax.
An ownership mismatch can mask an instance/attribute reason; zero in a later bucket does not mean the syntax is absent.
Uninspected modules are explicitly counted under other; no syntax category is guessed.

| Bucket | Declaration records |
|---|---:|
| removed | 0 |
| instance | 0 |
| decorated_or_attribute_referenced | 0 |
| syntax_scoped_initialize | 0 |
| generated_family_or_ownership_mismatch | 451 |
| whole_module_import_rule | 0 |
| other | 14,329 |

Protects imported files, including empty files; does not itself protect declaration spans.

## removed

0 records. Ten examples, or all available when fewer:

None.

Reason totals: {}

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

451 records. Ten examples, or all available when fewer:

- `NumberField.classNumber.congr_simp` — `Lib.Adelic.Adeles.IdeleModulus`; shared generated declaration across compiled modules
- `New.G.blockEmb.congr_simp` — `Lib.Adelic.AutomorphicForms.BlockPeriods`; shared generated declaration across compiled modules
- `New.HCParam.formalDegree.congr_simp` — `Lib.Adelic.AutomorphicForms.SmoothAlgebraicForms`; shared generated declaration across compiled modules
- `New.Space.toRatCoords.eq_1` — `Lib.Adelic.Landherr`; shared generated declaration across compiled modules
- `New.signedSpace.eq_1` — `Lib.Adelic.Landherr`; shared generated declaration across compiled modules
- `New.normNegOneIdele.congr_simp` — `Lib.Adelic.Landherr`; shared generated declaration across compiled modules
- `New.stdSpace.eq_1` — `Lib.Adelic.Landherr`; shared generated declaration across compiled modules
- `New.groupAlgElem.eq_1` — `Lib.Adelic.TraceFormula.CuspidalType`; shared generated declaration across compiled modules
- `New.signMatrix.congr_simp` — `Lib.Adelic.Unitary.ComponentsAndBlockSums`; shared generated declaration across compiled modules
- `New.signedSpace.eq_1` — `Lib.Adelic.Unitary.RationalPoints`; shared generated declaration across compiled modules

Reason totals: {"module source inventory and compiled ownership disagree": 185, "shared generated declaration across compiled modules": 266}

## whole_module_import_rule

0 records. Ten examples, or all available when fewer:

None.

Reason totals: {}

## other

14,329 records. Ten examples, or all available when fewer:

- `New.ratAdeles.eq_1` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.IsCovolOneLattice.rec` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.volÔ.eq_1` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.exists_hasFundDomain._simp_1_10` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.IsCovolOneLattice.mk._flat_ctor` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.exists_hasFundDomain._simp_1_4` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.exists_hasFundDomain._simp_1_7` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.exists_hasFundDomain._simp_1_6` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.exists_hasFundDomain._simp_1_5` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed
- `New.IsCovolOneLattice.casesOn` — `Lib.Adelic.Adeles.AdditiveCharacter`; source inventory planning budget exhausted; no edit proposed

Reason totals: {"native source inventory incomplete: source inventory New.Determinant.Twist.LongForms time budget exhausted": 54, "source inventory planning budget exhausted; no edit proposed": 14275}
