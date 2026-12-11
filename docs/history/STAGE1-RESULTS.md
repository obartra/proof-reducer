# Stage 1 results

Published scope: root-package target import closure. Dependency packages are
excluded. Lines exclude blank lines and comments. Tokens use the repository's
LeanLean counter. Compiled records count repeated copies in module environments;
source commands are a separate unit. Project gate tier: kernel.

## Release verification policy

The openai/math Nonvanishing and readable GRH results are at the accepted kernel
tier. RH archive results are at the rebuilt-kernel tier: every rebuilt module
is built and kernel-replayed, axioms are audited, and target statements are
compared exactly. Unchanged modules come from the pinned upstream compiled
build; full baseline replay is pending. This does not claim accepted kernel
assurance for the archive. Candidates whose rebuilt-module or target gates are
incomplete remain projected. Each export records the baseline proof-owner replay
coverage and observation time in its README and ARCHIVE-REPLAY-PROGRESS.json.

See [the archive profiling report](STAGE1-RH-ARCHIVE-2026-12-12.md) for the latest
coverage and the distinction between passed, pending and rejected candidates.

| Project / step | Files | Closure lines | LeanLean tokens | Compiled records |
|---|---:|---:|---:|---:|
| Nonvanishing / before module pass | 2924 | 441096 | 5842590 | 52554 |
| Nonvanishing / module pass | 2924 | 441096 | 5842590 | 52554 |
| Nonvanishing / declaration pilot | 2924 | 441085 | 5842447 | 52552 |
| Nonvanishing / bucket probes | 2924 | 441040 | 5841852 | 52534 |
| Nonvanishing / sweep (PR B) | 2924 | 439860 | 5822589 | 52496 |
| Nonvanishing / reference A (PR C) | 2924 | 437063 | 5771999 | 52344 |
| Nonvanishing / continuation A (PR D) | 2924 | 402864 | 5248718 | 49412 |
| Nonvanishing / generated-family relaxation (PR E) | 2924 | 399029 | 5187470 | 49092 |
| Nonvanishing / expected generated inventory (PR F) | 2924 | 399029 | 5187470 | 49092 |
| Nonvanishing / generated audit (PR G) | 2924 | 338757 | 4268818 | 44402 |
| GRH / before module pass | 803 | 299902 | 4512645 | 64741 |
| GRH / module pass | 803 | 299902 | 4512645 | 64741 |
| GRH / bucket probes | 803 | 299846 | 4511762 | 64737 |
| GRH / sweep (PR B) | 803 | 299720 | 4509749 | 64723 |
| GRH / reference A (PR C) | 803 | 298537 | 4492258 | 64528 |
| GRH / PR D–F | 803 | 298537 | 4492258 | 64528 |
| GRH / PR G, skipped | 803 | 298537 | 4492258 | 64528 |

| Rule / scope | Nonvanishing lines removed | Nonvanishing tokens removed | GRH lines removed | GRH tokens removed |
|---|---:|---:|---:|---:|
| Outside import closure; whole package | 27218441 | 431261336 | 11 | 35 |
| Declaration pilot; closure | 11 | 143 | 0 | 0 |
| Bucket probes; closure | 45 | 595 | 56 | 883 |
| Sweep; closure | 1180 | 19263 | 126 | 2013 |
| Reference A; closure | 2797 | 50590 | 1183 | 17491 |
| Continuation A; closure | 34199 | 523281 | 0 | 0 |
| Generated-family relaxation (PR E); closure | 3835 | 61248 | 0 | 0 |
| PR F; closure | 0 | 0 | 0 | 0 |
| Generated inventory audit (PR G); closure | 60272 | 918652 | 0 | 0 |
| Hint stripping; closure | 0 | 0 | 0 | 0 |

Whole-package module pruning: Nonvanishing 189309→2924 files,
27659537→441096 lines, 437103926→5842590 tokens. Outside-closure declarations
were not counted because those modules were not compiled. GRH 804→803 files,
299913→299902 lines, 4512680→4512645 tokens, 64746→64741 records. Closure
lines and tokens did not change in the module pass.

| Remaining eligible commands | A | B | C |
|---|---:|---:|---:|
| Nonvanishing after PR G | 0 | 71 | 853 |
| GRH | 177 | 37 | 65 |

The frozen cones contain 26773 Nonvanishing and 49961 GRH closure records.
A excludes references from surviving source commands after a fixpoint. B has
surviving tactic-hint references. C has surviving term or other references.
Instances, syntax, attributes, scoped commands, initialization, unmapped commands
and source owners of cone families remain protected. The optional lexical retry
is separate. The A column subtracts accepted PR G cuts from its frozen cohort; B/C counts
remain the frozen classifications. The optional lexical cohort was not rerun.

PR G adds `--audit-generated-inventory`: source anchors and unknown records must
match the source plan exactly; mapped compiler-generated non-source families may
appear, disappear or move owner, including families of retained definitions.
Each event is stored with module, key, source command, family and before/after
ownership in hash-bound provenance. Build, fresh kernel replay, axiom audit and
exact target statement comparison remain mandatory. Older publications retain
their original inventory policy. The generated guard affects inventory only;
source-reference and cone eligibility are unchanged.

PR G accepted 3089 Nonvanishing commands, removing 60272 lines, 918652 tokens
and 4690 net compiled records. Closure: 399029→338757 lines,
5187470→4268818 tokens, 49092→44402 compiled records; 2924 files.
Builds: 2 (one edited rebuild, one final warm rebuild); bisections: 0;
restored commands: 0. Fresh stock kernel replay, axiom audit and exact target
statement comparison passed. Independent source-plan/inventory/gate validation
passed before the current alias moved to A5. GRH was skipped.

New generated events: 1969 disappearances, 368 appearances, 30 owner changes,
0 kind changes; total 2367 across 2000 distinct keys. Helpers of retained source
commands account for 1017 events. Source anchors removed: 3089. Compiled records:
5058 disappearances minus 368 appearances =4690 net reduction.
Cumulative baseline-to-final generated events: 3252, including 885 historical
disappearances from earlier accepted steps. These event counts are not source
command counts. No kernel or statement failure occurred in PR G.
[PR G measurements, failures, validation and resources](STAGE1-GENERATED-AUDIT-2026-12-04.md).

The final source inventory rule is exact for source-command anchors and unknown
records. Generated families are audited. Cached dependency source/.ilean/.olean
hashes bind four external source-anchor modules under policy v2; source selection
spelling must match the declaration. Source-reference eligibility and all
mandatory proof gates remain unchanged. The optional same-path setup discount
was refused on Nonvanishing because Lake changed setup bytes; A5 used the
standard APFS clone estimate including setup writes.

PR E accepted 268 Nonvanishing commands. PR F compiled 1088- and 62-command
Nonvanishing candidates and 91/43/14/8/4-command GRH candidates; generated-helper
changes of retained definitions failed its finite allowance. No edited PR F
candidate reached a kernel gate. Those are inventory-policy findings, not
logical necessity proofs. [PR E mechanisms](STAGE1-GENERATED-2026-12-03.md),
[PR F receipts](STAGE1-PR-F-RERUNS-2026-12-04.md). Accepted project results have
no recorded kernel or target-statement failure.

Reproduction pins: readable GRH `72fead102f663d5c7a407964a13dc0cf9d977207`,
Lean 4.35.0; openai/math `3344da59991ed94f9ba711217b29c1d760badfa6`, Lean 4.34.1.
PR G runtime `c6123590b9b1f74d087eb326a96aafd4050ef27d`, stacked on PR 11
`2cc2bd2220f3ef75a89f702c3b5fe8d428cc3c58`. Retained workspaces, frozen cones,
source graphs, exact command arguments and evidence hashes are bound by the
[exact spec](../evidence/generated-audit-2026-12-04/nonvanishing/nonvanishing-generated-A5/spec.json)
and [independent validation](../evidence/generated-audit-2026-12-04/nonvanishing/nonvanishing-generated-A5/independent-result-validation.json).
Use the saved spec, or `reference-prune --finish-class-a --only-class A
--relax-generated-family --all-relaxed-a --audit-generated-inventory` with those
retained inputs and the spec’s hash-bound dependency artifact list. No project baseline or cone was rebuilt. No merges. Cost: $0.

The internal free-space floor is 15000000000 bytes; the Mac shutdown reserve
is 11000000000 bytes. Aggregate RSS limit: 36 GiB. PR G project parallelism: 4.
Project Comparator full tier is not claimed; Linux fixture full tiers are
separate. CI passed kernel fixtures on both pins, full fixtures on 4.35.0 and the
standalone full fixture on 4.34.1; pure checks: 98 at the final runtime pin. PR G CI used 22 rounded runner
minutes with 28 configured maximum minutes across four runs. Native v2 dependency
helper and same-path publication fixtures also passed on both Lean pins.

Earlier measurements: [module/pilot](WORKBLOCK-2026-12-01-REPORT.md),
[bucket probes](STAGE1-FOLLOWUP-2026-12-02.md), [sweep](STAGE1-SWEEP-2026-12-02.md),
[reference A](STAGE1-REFERENCE-2026-12-03.md),
[continuation A](STAGE1-FINISH-A-2026-12-03.md).

Final Nonvanishing run: 6473.049 s; peak aggregate RSS 16664264704B (15.520 GiB); minimum host free 51722838016B. Current alias: generated-g-1204/nonvanishing-generated-A5/result. Total closure declaration pruning removed 102339 lines and 1573772 tokens from the retained baseline; GRH removed 1365 lines and 20387 tokens. Both verified baselines, Mathlib/helper caches and all publication records remain retained.


## RH archive verification status (2026-12-09, 23:28 UTC)

| Scope / tier | Modules removed | Lines removed | Tokens removed |
|---|---:|---:|---:|
| Accepted kernel, RH archive |0|0|0|
| Rebuilt-kernel, A005 |71|4534|74838|

A005 gated and locally published at rebuilt-kernel. A005 completed all 93 rebuilt-module replay checks. Its 71-module set contains the five A002 cuts; these results must not be added. Baseline proof-owner replay is 7792/146,440. The namespace-aware B plan aborted on a multiline namespace-open dependency and has zero published savings. [Measurements, gates and release limits](STAGE1-RH-ARCHIVE-2026-12-12.md).

A005 removes 919 compiled records; all six mandatory rebuilt-kernel checks passed.
