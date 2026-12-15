# Phase A1 — SardMoreira reconciliation

Status: DONE. Pin: SardMoreira 2786449d, Lean 4.36.0. Gate tier: prior
kernel policy; A6 revalidation pending. One unchanged counter applied to
retained baseline and fully patched outputs; no compiler build or edit of
retained results.

R010 closure: 40,239 to 35,374 tokens, 4,865 saved. Whole package:
43,385 to 36,148, 7,237 saved, 68 commands. Fast closure: 40,239 to
35,169, 5,070 saved. Whole package: 43,385 to 35,943, 7,442 saved,
69 commands. The four outside-closure modules account for 2,372 removed
tokens. One additional ContDiff command accounts for 205. The 2,167-token
apparent gap is therefore 2,372 minus 205, not comments/docstrings.

Both complete patch series were compared: ToMathlib identical; SardMoreira
patch differs by the extra command. Every R010 command span is retained in
the fast removal set. Details and hashes: evidence/sard-reconciliation.json.

Decision: label the matched pair's old path current slow path, not v0.2.
No speedup multiple. No new gate acceptance inferred from recounting.
