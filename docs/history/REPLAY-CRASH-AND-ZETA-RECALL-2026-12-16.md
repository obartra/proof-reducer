# Replay crash classification and Zeta recall

SardMoreira's stock-checker diagnostic is an **infrastructure process crash**, not a reported kernel rejection of a declaration. Both invocations exited 139. The macOS crash reports show:

```text
EXC_BAD_ACCESS / SIGSEGV
lean_name_eq
l_Lean_findOLean
l_replayFromImports
```

The checker logs contain Lake dependency URL notices but no declaration-level error or named rejection. **Exact failing declaration: not identified by the available evidence.** The faulting task was looking up a module name, before checking its declarations. Neither an exact lemma nor proof validity can be inferred from this crash; the underlying SDK defect is undiagnosed. Normalizing redundant CLI prefixes to the same required module union also crashed. Both failures and original clocks remain recorded.

Zeta's automatic recall is **0/47 names**, while an explicit joint probe removes **47 names in 47 distinct source commands** through the complete current gate. This is the fixed miss protocol, not overall project recall. The automatic causes are:

| Cause | Names | Reason the planner retained them |
| --- | ---: | --- |
| Contextual wrappers | 19 | Seven `open … in`, six `omit … in`, six `set_option … in` commands lacked general certified nested command handling. |
| Reference cascade | 25 | References from other retained members of the 47-name group kept supporting declarations. Wrapper protection therefore propagates to their callees. |
| Unresolved lexical field-name matches | 2 | Conservative unresolved matches retain `W21.hf` and `W21.hf'`; these are not authenticated compiled references proving semantic need. |
| Local instance | 1 | Local instance/registration protection retains `instCoeForallRealForallComplex_zeta23`. |

No `csimp` lemma occurs in these 47. The broad wrapper, reference and name-resolution changes were not implemented in the released planner. A successful manually constrained joint probe is not an automatic planner result.

The other seven mapped deletion trials all leave source/elaboration names required by retained code unavailable:

| Mapped name(s) | Recorded build failure |
| --- | --- |
| `smul_pf`, `c_smul_pf`, `pf_smul_c` in `Mathlib.Tactic.LinearCombinationPrime` | Unknown identifiers at quotation precheck in the AdditiveCombination tactic source. |
| `Zeta23.PrimeSide.LocalHypsCoreW.a_pos`, `.b_pos` | Invalid field notation after deleting the lemmas used by retained code. |
| `Zeta23.ThmD.atD_tau_eq` | Unknown identifier in a retained proof. |
| `CS.ext_iff` | Its mapped command owns the entire `@[ext] structure CS`; deleting the command also removes `CS`, producing `Unknown identifier CS`. |

These are source-build failures in the recorded retained-project contexts. They establish neither individual constant necessity nor global minimality; in particular, deleting a whole structure command is not the same as deleting only its generated helper. Two additional compiled cone-owner protections and the original 63-name comparison pool remain unchanged.

The machine-readable [assessment evidence](../evidence/unattended-takeover-replay-crash-recall-assessment.json) binds both crash reports/receipts, all 47 cause memberships and the seven verified build logs. No proof gate, default or historical receipt is changed.
