# Experimental effectiveness modes

This page measures source reductions within the files needed by each target.

**Selection profile · `extract`.** Historical proof-reducer measurements here predate the profile flag. They cover target-directed extraction without a numbered-family filter. The original checks and limitations still apply.

Batteries (`List.headD_eq_head?`) figures are **for this theorem only**. SardMoreira (`dimH_image_le_sardMoreiraBound_of_finrank_le`) figures are **for this theorem only**. The zeta23 figures cover the 17 Solution targets in `comparator.json`. They exclude the separate ξ′ and bandwidth-one results.

Current status: Phase E closed partial/blocked after three read-only diagnostics. The strengthened dependency gate is
blocked on Lean 4.34 after two compiler failures. No new removals, precision,
recall or release acceptance is established. Defaults stay unchanged.

## Public API proposals

`report --fast --aggressive` adds a separate `public_api_proposals` section. It
shortlists root-package attribute-tagged lemmas and instances outside the kept
compiled cone. Each proposal needs an authenticated mapped source range, one
whole declaration parsed by Lean's unchanged parser, and no surviving compiled
term or source reference after a joint hypothetical deletion-set fixed point.
The ordinary proposal list is unchanged. Proposed public API removals have their
own category and do not become edits.

This first implementation retains unknown wrappers, private decorated commands,
attribute arguments outside its supported grammar, external attribute
registrations, deriving families, invalid metadata and unparsed ranges. These
are coverage limits, not claims that those declarations are needed. Unmapped
examples and scratch commands are not inventoried. Hashes, parser request/output
and proposed selectors are bound in the analysis checkpoint.

The option currently requires `report --fast` without `--only`. Trim and full
reports reject it before running a pipeline. The report states that no gate or
cluster bisection was run. Full current gates and cluster bisection remain
required before any such source edits can be accepted; this diagnostic mode
cannot supply their authority.

## Deep proof changes and measurements

Deep linter-guided proof rewriting and declaration-pruning fixed points are
blocked by the current gate prerequisite. No regular-expression rewrite of kept
proofs, guessed linter fix or historical receipt substitutes for it. No `--deep`
mode is advertised as implemented.

The requested full-gate aggressive/deep measurements on three corpora and the
recall pool remain untested. Original recall denominators are 58 Batteries and
63 zeta23 names; historical coverage uses its prior policy only. No extra saving,
precision, restore rate or performance benefit follows from proposal counts.
v0.6.0 is held alongside the earlier releases.

## Diagnostic validation

The Lean4.35.0 analysis fixture passed in47.630s, with sampled aggregate
RSS/footprint1.907/0.713GB decimal. It proposes an unused root simp lemma and
instance, while keeping actual compiled/source references, private decorated
commands and external attribute registrations. It does not invoke A6 or trim.
[Fixture selectors, logs and hashes](evidence/unattended-E1-aggressive-native-435.json).

All three independent diagnostics completed on already compiled unpruned inputs.
These are available compiled root-module scopes at the original targets, with no
whole-package saving, source build, strengthened gate, bisection, precision or
recall claim. Source and compiled-root fingerprints stayed unchanged.

| Corpus / pin | Ordinary command candidates | Separate public API proposals | Shortlist | Retained by kept references | Retained without exact parser certificate | Supervised wall(s) | RSS / footprint(GB decimal) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Batteries /4.35.0 |13|23|25|2|0|34.195|1.866 /0.690|
| SardMoreira /4.36.0 |69|25|28|1|2|460.237|8.781 /2.784|
| zeta23 /4.33.0-rc2 |502|24|58|2|32|1131.802|8.599 /2.934|

Targets remain `List.headD_eq_head?`, the original Sard target, and all17 original
zeta headline targets respectively. Missing exact parser certificates are
conservative retention, not claims that syntax is invalid or declarations are
needed. No default changes or performance comparison follows from these different
mode/cache observations. Full current gates and cluster bisection remain blocked.
[Complete proposal selectors and artifact bindings](evidence/unattended-E1-public-api-results.json).

Exact constant-name overlap with the original disagreement pools is diagnostic
only: Batteries has2 ordinary and16 public-API-proposed names out of58, leaving40
not proposed; zeta has6 ordinary and0 additional proposed names out of63, leaving57.
Source-command grouping differs from constant names. These overlaps do not establish
accepted-removal coverage, precision, recall or neededness. Current-policy gate
tested coverage remains0/58 and0/63; historical receipts stay prior-policy only.
The unresolved named syntax remains in the63-name denominator.

The first result curator refused a stale test-plan pool digest. The correction
uses the canonical authenticated-edit request's pool digest plus the original
comparison digest, matching the existing frozen probe's authentication. No pool,
old plan, runtime, native outcome or budget was changed. Raw curation diagnostics
remain with the run records. Deep rewriting and full-gate measurements are still
blocked; Phase E ended early after its independent work, with v0.6.0 held.
