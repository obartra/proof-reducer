# Recall measurements

These measurements count the removable names found by the planner among those tested separately by the gate.

**Selection profile · `extract`.** Historical proof-reducer measurements here predate the profile flag. They cover target-directed extraction without a numbered-family filter. The original checks and limitations still apply.

Batteries (`List.headD_eq_head?`) figures are **for this theorem only**. SardMoreira (`dimH_image_le_sardMoreiraBound_of_finrank_le`) figures are **for this theorem only**. The zeta23 figures cover the 17 Solution targets in `comparator.json`. They exclude the separate ξ′ and bandwidth-one results.

The Batteries leaner-only comparison has 56 names. Of these, 28 additional names jointly passed the current gate, eight were needed by retained project code or compilation registrations, and twenty remain protected. Sixteen protected names are compilation simplification (`csimp`) lemmas; those stay protected because they affect compiled behavior. The existing classification evidence lists every name.

All 28 gate-removable misses were retained by one analysis cause: the blanket `attribute_or_wrapper` branch in `fastmap.classify`. They map to 28 distinct commands. Each witness in [the cause evidence](evidence/unattended-takeover-Batteries-recall-causes.json) records the original rule, source range, command identity and source hash. None was in the target cone. Surviving references may provide additional retention after a correction.

The general correction proposes a definition only when Lean's parser certifies exactly one whole ordinary definition and every attribute range contains only bare `expose`, `inline` or `specialize`. These compiler attributes concern the owning definition's exposure, inlining or specialization. They do not justify blanket protection for an otherwise unused definition. Source and compiled reference closure still restore definitions used by retained commands. Unknown wrappers and attributes, arguments, `simp`, `csimp`, external registrations, instances, deriving and invalid inventories stay protected. All source builds, stock replay, data identity, axiom and exact statement checks remain mandatory.

The correction passes pure controls, a native Lean 4.35 control and a fresh complete Batteries gate. All 28 misses are now accepted. Total accepted source commands increase from 13 to 46, including five additional commands outside this miss set. The one-file target closure goes from 7,719 to 5,019 tokens, saving 2,700 tokens rather than the previous 940. The 28 misses are 28 distinct source commands. Within the gate-removable subset of the fixed 56-name protocol, recall improves from **0 / 28 names** to **28 / 28 names**. The twenty named-rule protections and eight context-needed names are excluded from this denominator, rather than assumed removable. This is a scoped miss-set measurement, not whole-package recall. Names and commands are separate units even though these names each map to one command.

In v0.5.0 the planner removed 44 of the 47 names below. See the [per-name evidence](evidence/v050-wrapper-results.json) and [scope](releases/v0.5.0.md).

### Historical probe before wrapper support

Zeta23's fixed-version base corpus passes 502 source-command removals. Its corrected recall probe passes a joint set of **47 additional names, mapping to 47 distinct source commands**, through the complete current gate. The automatic planner still retains all 47, so recall is **0 / 47 names** in the gate-removable subset of the mapped 56-name miss protocol. This is not whole-package recall and the explicit probe does not raise the automatic trim count to 549. Seven other mapped deletions fail source compilation in their recorded retained-project contexts; two commands retain named cone-owner protection. No compilation simplification names occur in this mapped Zeta set. The original 63-name comparison pool remains intact: six earlier historical entries are not upgraded, and one unresolved syntax entry remains outside the mapped protocol.

| Original Zeta retention cause | Names | Jointly gate-removable | Source-required in tested context | Protected |
|---|---:|---:|---:|---:|
| Surviving source or compiled references | 33 | 27 | 6 | 0 |
| Non-ordinary or unrecognized command head | 19 | 19 | 0 | 0 |
| Decorated/wrapped or references outside declaration ranges | 2 | 1 | 1 | 0 |
| Source command owns a compiled target-cone constant | 2 | 0 | 0 | 2 |

[Per-name classifications](evidence/unattended-takeover-zeta23-recall-classification.json) include exact original keep witnesses, source ranges, source hashes, trial contexts and compiler-error witnesses. The seven failed deletions are context-dependent: three quotation-precheck references, two structure-field projections, one retained theorem reference, and one command co-owning a still-used structure. They do not prove global minimality or that each individual constant is indispensable.

Keep the general reference rule: a different joint deletion context passing does not prove an original reference edge is spurious. Improving it requires authenticated producer/consumer context and alias/family closure controls. Keep unknown wrappers until Lean certifies their nested ownership and full source extents; prefix stripping is not a safe general fix. Keep external registration checks until their independence is established. The 47 measured misses therefore remain visible limitations rather than corpus-name exceptions. The implemented compiler-attribute correction fixes Batteries, but does not establish these broader Zeta certificates. More precise generic analysis is deferred. The two compiled cone-owner protections must stay to preserve exact data bodies, even when the referenced shared helper is a proof. No gate was weakened.

## Same-version v0.3.1 validation

The maintainer requires all three corpora on the fixed implementation before v0.3.1. Batteries has passed on that implementation. Fresh SardMoreira (including emitted patches) and Zeta23 runs have both passed on exactly the same frozen implementation as Batteries. No result from the earlier version is upgraded.

| Corpus | Earlier accepted source commands | Fixed-version accepted commands | Earlier closure token savings | Fixed-version closure token savings | Earlier whole-package token savings | Fixed-version whole-package token savings |
|---|---:|---:|---:|---:|---:|---:|
| Batteries | 13 | 46 | 940 | 2,700 | 222,921 | 224,681 |
| SardMoreira | 69 | 69 | 5,070 | 5,070 | 7,442 | 7,442 |
| Zeta23 | 502 | 502 | 72,914 | 72,914 | 545,132 | 545,132 |

Whole-package savings include separate module cuts. The target closures contain one file for Batteries, nineteen for SardMoreira and 190 for Zeta23. Counts in this table are source commands; they do not count compiler-generated declarations or module cuts as additional commands. All same-version gates, Sard patched-input gates and recall evidence are complete. Publication still requires final documentation, PR and main checks.


The fixed-version SardMoreira run and emitted patches passed the full gate with the same 69 source commands. Closure and whole-package savings are unchanged, including line savings of 397 and 588 respectively. [The same-version evidence](evidence/unattended-takeover-v031-SardMoreira-pass.json) binds its exact implementation to Batteries.

Zeta recall first passed provisional source/inventory checks for 49 names, but its mandatory data identity check rejected the set: the body of kept data definition `RectangleIntegral'` switched from a shared `HIntegral'` proof helper to a new proof helper. This is a substantive rejection under the unchanged exact-data rule; none of the 49 is accepted by that failed probe. One general conservative correction retains every source command owning a compiled target-cone constant, including shared proof helpers. Two names receive this named protection. The corrected probe tested the remaining 54 names, rebuilt its planning seed and passed the full gate for the final joint47. Seven source-build failures were reviewed separately. The original failed gate and all clocks remain preserved; no kernel result was reused.

The fixed-version Zeta23 full gate passed the same 502 source commands and all seventeen targets. Closure savings remain 72,914 tokens and 5,173 lines; whole-package savings remain 545,132 tokens and 37,047 lines, including module cuts. [Same-version evidence](evidence/unattended-takeover-v031-zeta23-pass.json) binds the implementation to Batteries. Fresh validation took 4,347 seconds, with 23.574 GB peak RSS and 11.180 GB committed footprint; no matched speed comparison is claimed. Corrected recall subsequently passed as described above.
