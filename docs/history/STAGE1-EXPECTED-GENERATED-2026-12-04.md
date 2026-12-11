# PR F: expected generated inventory

Implementation `28e27a87300335c7c0f00ab24396eaad6a2b8a7f` stacks on PR 10
(`d169283c8fd194db515fae13daeb967c8f3b54a9`). Project results are unchanged:
initial copy admission refused before any project candidate copy or rebuild.
After space recovery, both projects made compilation attempts and failed the
finite inventory check; see the [rerun report](STAGE1-PR-F-RERUNS-2026-12-04.md).
The published results remain unchanged. Retained baselines, cones, current/prior
results, caches, setup files, logs, receipts, provenance and evidence remain.
Only pre-approved failed-candidate generated scratch was erased. External spend
0; merges 0.

## Inventory rule

`--expected-generated-inventory` requires the existing bounded reference path:
`--finish-class-a --only-class A --relax-generated-family`. Add
`--all-relaxed-a` to consider all canonical A commands together, including the
old A cohort. Source references and other retention anchors stay fixed.

The runner computes a finite manifest from the immutable baseline compiled
inventory, original hash-bound `.ilean` source-command mapping and selected
edits **before each build**. Recognized congruence, equation, match/proof and
auxiliary suffixes require a unique deleted source ancestor. A separately
authored declaration with a generated-looking name cannot be included through
its parent. Cone-owned families and unknown families remain exact-plan only.
Candidate names are never tested against a wildcard allowance.

The actual inventory must equal the source edit plan plus only the listed
changes: existing helper copies may disappear, and their canonical owner may
move to an existing surviving copy. New keys, new copies in other modules,
inconsistent owners, changed declaration kinds and all other changes fail.
The manifest, actual compiled inventory and check receipt are hash-bound.
Resuming a published `expected-generated-v1` plan recomputes its allowance from
the frozen mapping and rechecks the actual inventory. Provenance records actual
removed copies and owner changes; compiled-record totals use actual inventory.

Stock kernel replay, independent axiom audit and exact rendered target
statement/owner comparison are unchanged and mandatory. Build-only batches
cannot publish. Bisection starts only after an actual failed candidate.

This rule covers helpers belonging to deleted declarations. It does not excuse
a retained definition's helper when a caller proof is deleted. That distinction
matters for PR E's `lowCanonicalPrimeFamily.congr_simp` and other realization
ownership changes. The broader interpretation was asked asynchronously; it has
not been inferred or enabled.

## Classification and initial project admissions

The retained Nonvanishing and readable GRH baseline/cone/source bindings were
reused. Read-only classification reproduces these live cohorts:

| Project | A commands | B | C | A lines | A LeanLean tokens | A assigned records | Cumulative expected helper keys / copies |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nonvanishing |3089|71|853|60272|918652|4436|827 / 830|
| GRH |177|37|65|1711|24874|333|29 / 29|

All listed helper keys were already included in the old global-key removal
plans. The new policy permits finite disappearance/owner variation; it does
not blanket-exempt retained definitions' generated families.
These allowances include previous accepted source cuts. The newly proposed A
owners account for 549 keys / 552 copies in Nonvanishing and 13 / 13 in GRH;
the other 278 / 278 and 16 / 16 belong to prior cuts. These are allowed baseline
families, not accepted new removals.

Host free space fell below the controller's 27.15 GB metadata-start threshold.
No project source snapshot/candidate/build began. The actual tool copy
admissions were then checked without performing a copy:

| Project | Free bytes at copy check | Required bytes | Exact shortfall bytes | Copies / rebuilds |
|---|---:|---:|---:|---:|
| Nonvanishing |26803826688|29560505344|2756678657|0 / 0|
| GRH |26802483200|28693611520|1891128321|0 / 0|

Shortfall includes one byte because admission requires free **greater than**
the recorded requirement. Requirements include the 15 GB hard floor, 11 GB Mac
shutdown reserve and APFS clone metadata budget (16 KiB per tree entry plus
64 MiB). They are not allocated-folder caps. GRH stopped at its refused disk
check as requested. No bisect ran because no candidate compiled or failed.

The full Nonvanishing cohort forecasts 601 edited / 2890 affected modules and
16110669919 write-budget bytes, requiring 42647540831 free bytes with its
536870912-byte finalization margin. GRH forecasts 89 edited / 707 affected
modules and 9950445681 write-budget bytes, requiring 42250445681 with its
6300000000-byte export/metadata margin. Those are conservative prospective
budgets, not physical APFS allocation measurements.

| Project | Removed commands | Lines | Tokens | Compiled records | Published closure files / lines / tokens / records |
|---|---:|---:|---:|---:|---|
| Nonvanishing |0|0|0|0|2924 / 399029 / 5187470 / 49092|
| GRH |0|0|0|0|803 / 298537 / 4492258 / 64528|

At the initial refusal point, no edited project inventory or kernel gate had
run. Subsequent reruns and their inventory-stability findings are reported
separately. These remain retained verified results, not new trim successes.

## Validation and resources

90 initial pure tests passed. A native four-module fixture creates two
`demo.congr_simp` copies, deletes their source owner and caller proofs, and
asserts that the precomputed allowance accepts both disappearances while the
legacy exact-key plan rejects them. The stock kernel replay, axiom audit and
exact target statement check pass. A subsequent unrelated compiled declaration
is rejected. Pure fixtures also cover owner movement, new copies/keys, changed
kinds, source-authored generated-looking names, cone membership, changed input
bindings and tampered publication evidence.

| Native validation | Wall seconds | Peak measured owned RSS bytes | Minimum free bytes |
|---|---:|---:|---:|
| Lean 4.34.1 generated-copy fixture |43.862|3612016640|27222331392|
| Lean 4.35.0 generated-copy fixture |34.309|3585032192|27227557888|
| Reused 4.34 tiny reference input, two deletions + complete gate |15.660|1864990720|27222609920|
| Resume its expected-inventory publication, zero rebuilds |1.026|46989312|27219959808|

The retained tiny input is a prior dependency-free fixture, not a project
baseline. Its new published result and subsequent resume validate the complete
new plan/inventory/provenance path without any baseline rebuild. It does not
contribute to the project result table. Its actual inventory has two remaining
records, matching its size and provenance.

A final compatibility check made read-only cone accounting consume the verified
actual inventory for the new plan format. Its regression preserves a surviving
helper copy while counting the two actually missing occurrences. Eight targeted
logic checks pass locally; an audit of the retained tiny publication reports
four baseline records, two removed, one in the cone and one kept outside it.
The expanded 91-test local suite was attempted after host free space fell below
the Mac floor plus shutdown reserve: five failures and two errors were resource
refusals in existing copy/export/time fixtures. No floor was lowered to rerun
them. Current-head pure validation uses a two-minute Linux check run with
`workflow_dispatch` input `checks_only: true` after the kernel/full run completes.
Compiler jobs are skipped in that mode. The combined configured timeout cap
is 24 runner minutes, below this block's 30-minute cap. Kernel-related source
is unchanged by the accounting-only follow-up; its exact comparison is retained.

Tiny native fixtures use explicit 128 MiB build / 64 MiB export allowances;
the production 15 GB floor and 11 GB shutdown reserve remain. The project
controller independently requires startup headroom and checks each real
copy/build/export budget; the outer supervisor stops at 27 GB and 36 GiB RSS.
One compiler job at a time. No protected files were erased in this block.
Initial host free: 27360169984 bytes. Free space is host-wide and other jobs
remain untouched. Latest/free minimum observations and CI outcome are retained
in the run receipts and PR checks.

Hosted validation passed. [Kernel/full/stream run 47314764466](https://github.com/obartra/proof-reducer-dev/actions/runs/47314764466)
at `7dd667f` passed all three jobs: 90 pure tests, 11 kernel fixtures and one
stream comparison on each Lean pin, four applicable 4.35 full-tier tests
(seven explicitly kernel-only cases skipped), and the standalone 4.34 full-tier
challenge. [Current accounting-head run 47317639672](https://github.com/obartra/proof-reducer-dev/actions/runs/47317639672)
at `aef408e` passed all 91 pure tests; both compiler jobs were skipped as requested
by `checks_only: true`. All kernel-related source files are byte-identical to
the kernel/full-tested commit. The reporting-only delta is independently tested.

Total: 914 runner seconds / 18 rounded minutes, within the 30-minute block cap;
combined configured timeout maximum 24 minutes. Standing included-quota/$0-limit
confirmation reused. The new manual-only workflow file returned 404 because it
was not registered on the unmerged branch. The existing registered workflow's
checks-only input supplied the fallback; no repository setting change or merge.
The native host supplied kernel fixtures; full-tier validation ran on Linux.

Resource snapshot 2026-12-04 10:40:14 UTC: 23591247872 free bytes;
minimum observed 23292600320 bytes. Peak measured native-fixture owned RSS:
3612016640 bytes. No local project compiler or CI job remains. No project baseline
or cone rebuild, run payload/setup erasure, merge or external spend occurred.

## Reproduction

Use the source/compiler and frozen graph/cone pins in
[STAGE1-RESULTS.md](STAGE1-RESULTS.md) and the PR E reproduction evidence. Current
Nonvanishing input is `relax-e-1203/nonvanishing-refined-recovery`; GRH is
`reference-1202/grh-final-prune`, under `${HOME}/stage1-runs`.

Exact commands and resource policy live in
`${HOME}/stage1-runs/expected-f-1204/*-spec.json` and `block-policy.json`.
The opt-in suffix is:

```
reference-prune --finish-class-a --only-class A --relax-generated-family \
  --all-relaxed-a --expected-generated-inventory
```

Use a new disjoint output. Reuse the retained verified baseline and frozen cone;
never rebuild either as a fallback. Only a complete kernel gate may advance a
current alias. Copy refusal means no project pruning took place.
