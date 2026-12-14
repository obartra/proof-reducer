# Nonvanishing: read-only diagnostic report

Repository: openai/math, original R001 commit
`3344da59991ed94f9ba711217b29c1d760badfa6`, Lean 4.34.1, Mathlib
`d13f23b723b8a846827a245b89c10fc7d3f11612`. Target:
`OAI.riemannZeta_ne_zero_of_seven_eighths_lt_re`.

The read-only `report --fast --profile` completed on the authenticated retained,
unpruned R001 target closure. It proposed 5,766 source commands: 5,054 public
lemmas, 566 public definitions and 146 explicitly private commands. These are
unverified candidates in the available compiled root-module scope. They are not
accepted removals, package extraction results, or precision and recall measurements.

The supervised report took 3,708.188 seconds. Its aggregate sampled peak RSS was
12.750 GB and committed footprint was 7.357 GB, in decimal units. The inputs were
already compiled; no update, cache download, project build, proof gate, input edit
or patch emission was performed. All 3,635 source/configuration files and the
compiled-root fingerprint matched their authenticated identities before and after.
[Diagnostic results and artifact bindings](../evidence/unattended-backlog-Nonvanishing-analysis.json).

Historical R001 had two separate scopes: package extraction from 189,309 to
2,924 files and 437,103,926 to 5,842,590 LeanLean tokens, followed by closure
pruning from 5,842,590 to 4,268,818 tokens. Those remain prior-policy kernel
results. This new diagnostic does not reproduce the package extraction or upgrade
that historical gate. The revised definition check is being certified separately;
accepted current-policy savings remain unknown.

The project README and Comparator README were read. Shared caches, baselines,
SDKs and all original evidence are preserved. No upstream post, patch offer or
curated-task claim has been made.

The first report stopped before analysis because its guard interpreted a quoted
Lean package name as a literal directory. The general correction matches stock
Lake on 59 actual names and four synthetic cases. The completed diagnostic kept
its original two-hour clock and storage budget. No dependencies were missing or
fetched. [Setup correction](../evidence/unattended-backlog-Nonvanishing-setup-correction.json).

A future validated run can preserve named declarations through the CLI's `--keep`
file. No patch application instructions are offered for these unverified proposals.
