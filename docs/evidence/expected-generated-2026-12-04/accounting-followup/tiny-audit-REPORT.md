# Cone accounting

root-package compiled declaration records (module, Lean name); repeated copies counted

Closure: 4; target cone within the closure: 1.
Outside cone and kept: 1 (25.00%).

Reasons are exclusive and follow planner precedence: shared ownership, module inventory availability/agreement, then command syntax.
An ownership mismatch can mask an instance/attribute reason; zero in a later bucket does not mean the syntax is absent.
Uninspected modules are explicitly counted under other; no syntax category is guessed.

| Bucket | Declaration records |
|---|---:|
| removed | 2 |
| instance | 0 |
| decorated_or_attribute_referenced | 0 |
| syntax_scoped_initialize | 0 |
| generated_family_or_ownership_mismatch | 0 |
| whole_module_import_rule | 0 |
| other | 1 |

Protects imported files, including empty files; does not itself protect declaration spans.

## removed

2 records. Ten examples, or all available when fewer:

- `leftDead` — `Left`; outside target cone; deletion passed the unchanged gate
- `rightDead` — `Right`; outside target cone; deletion passed the unchanged gate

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

0 records. Ten examples, or all available when fewer:

None.

Reason totals: {}

## whole_module_import_rule

0 records. Ten examples, or all available when fewer:

None.

Reason totals: {}

## other

1 records. Ten examples, or all available when fewer:

- `shadowDead` — `Left`; ordinary command retained by bounded plan or restored after a failed trial

Reason totals: {"ordinary command retained by bounded plan or restored after a failed trial": 1}
