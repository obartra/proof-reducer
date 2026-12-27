# Comparison with other tools

## Related projects

We haven't run these two. The descriptions come from their own documentation, read in December 2026.

**[lean-strip](https://github.com/eth-sri/lean-strip)** is the closest tool to proof-reducer. It also removes what a project's main theorems don't need, then rebuilds and checks the result. Its authors report that Comparator accepted 735 of 739 results from the Palomar registry after stripping, with 36% of Lean tokens removed overall. That is far broader testing than ours.

| | lean-strip | proof-reducer |
|---|---|---|
| Targets | A Comparator configuration | Theorem names |
| Final check | Comparator | Lean's kernel and a comparison of each target's compiled statement |
| Output | Edits the project and keeps the originals, or a dry run | A separate copy and patches |
| Choosing what stays | Fixed rules | Fixed rules and an optional keep file |

Try lean-strip first if your project already has a Comparator configuration. proof-reducer may suit you better if you want to choose what stays or review patches.

**[OpenAIproofs](https://github.com/b-mehta/OpenAIproofs)** is Bhavik Mehta's smaller version of several openai/math results, including Schanuel, Beal and the Riemann hypothesis. It removes unused code, shortens proofs and moves them to a newer Lean. Start there if you need one of those results.

lean-strip and proof-reducer both have to build a project before they can reduce it. That can be the hardest step for a very large proof.

# Measured comparison with leaner and #show_unused

This comparison measures overlap between proposed deletions in two target closures.

**Selection profile · `extract`.** Historical proof-reducer measurements here predate the profile flag. They cover target-directed extraction without a numbered-family filter. The original checks and limitations still apply.

Batteries (`List.headD_eq_head?`) figures are **for this theorem only**. The zeta23 figures cover the 17 Solution targets in `comparator.json`. They exclude the separate ξ′ and bandwidth-one results.

Measured 2026-12-10 on the same retained, unpruned target closures used for the
v0.1 results. No original source, baseline or published result was modified.
These are two corpus measurements, not a general ranking. Every overlap in
the following table counts **constant names**, not source commands, against
the same proof-reducer v0.1 accepted set. The 13 Batteries names correspond
to 11 source commands. Later merged-path command precision and the frozen
leaner-only recall pool are separate measurements, not a mixed-version
overlap table.

| Corpus | Tool | Reported constant names | Overlap with v0.1 accepted constant names | Analysis seconds | Edited output builds? |
|---|---|---:|---:|---:|---|
| Batteries | leaner | 63 | 5 / 13 | 1.515 | No: its `--delete` output fails |
| Batteries | `#show_unused` | 162 (146 mapped source names) | 13 / 13 | 1.226 | Read-only diagnostic; instrumented file elaborates |
| Batteries | proof-reducer v0.1 | 13 names / 11 commands removed | 13 / 13 | See end-to-end times below | Yes, kernel tier |
| zeta23 | leaner | 522 (520 mapped source names) | 459 / 495 | 108.178 | No: its `--delete` output fails |
| zeta23 | `#show_unused` | 0, in `Solution` only | 0 / 495 | 88.499 | Read-only diagnostic; instrumented file elaborates |
| zeta23 | proof-reducer v0.1 | 495 names / 495 commands removed | 495 / 495 | See end-to-end times below | Yes, kernel tier |

`leaner` finds more candidates than our accepted set. Its automatic deletion did
not yield a building project on either input. `#show_unused` is faster and
reports all 13 names we accepted on the one-file Batteries control, plus many
more names; it does not edit or gate a project. Its zero on zeta23 does not mean
there is no dead code: the original 17 targets are wrappers in `Solution`, while
the unused library declarations reside in imported files. Its documented scope
is the current file. We did not flatten the library or change the targets to
make that command whole-program.

## Inputs and tool policy

| Corpus | Source pin | Compiler | Root-package closure | Targets |
|---|---|---|---:|---|
| [Batteries](https://github.com/leanprover-community/batteries/tree/66e469188fe07963e5cf666c7d4433f45b8131c5) | `66e469188fe07963e5cf666c7d4433f45b8131c5` | 4.35.0 | 1 module | `List.headD_eq_head?` |
| [zeta23](https://github.com/anthropics/formal-math/tree/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23) | `6bb031d7ecd6f25331359cd20e5d4333f389da9b` | 4.33.0-rc2 | 190 modules | Original 17 `Solution` targets; full list in evidence |

The requested [Reservoir entry](https://reservoir.lean-lang.org/@SrGaabriel/leaner)
points to `SrGaabriel/leaner`, which redirects to
[gmntl/leaner](https://github.com/gmntl/leaner). We used current repository commit
`4bbe793f7bcf69f6c74717b7a6290243de44cca4` (2026-09-26), not the older
`72defe4` displayed in Reservoir metadata. Its source declares 4.30.0-rc2 in a
UTF-16 toolchain file. We built the unmodified tool with each corpus's actual SDK
using `lake --keep-toolchain build`; no dependency or algorithm was ported.
Builds succeeded in 37.171 seconds (4.35.0) and 28.972 seconds (4.33.0-rc2).

The invocation adds the original theorem names as entry points and enables
`--theorems`, which is off by default. All normal roots remain enabled: instances,
simp/ext lemmas, exports, externs, initialization and aliases. Its analysis also
handles selected source `open` references. The experiment uses copies of the
already verified module-closure baseline: it excludes zeta23's separate
`Challenge` stub, which intentionally declares the same theorem names as
`Solution`. No declaration pruning occurred before either competing analysis.

[`#show_unused`](https://leanprover-community.github.io/mathlib4_docs/Batteries/Tactic/ShowUnused.html)
is implemented in Batteries and re-exported by Mathlib. We used the exact
Batteries source/cache belonging to each input pin. A private copy of the target
owner's file imports the command and appends `#show_unused` with the same targets.
Its warnings are collected as Lean JSON diagnostics, then that private source is
restored before leaner runs. Batteries diagnostic names are resolved against the
compiled inventory because the command prints them relative to namespace `List`;
all 162 resolve uniquely. Sixteen are generated or other non-anchor records.
Raw record counts are not presented as source-command counts.

## Deletion and rebuild findings

`leaner --delete` reports 62 deletions and one skip for Batteries; 290 deletions
and 232 skips for zeta23. Its printed file count repeats the deletion count;
the experiment retains the actual edited files and full logs. We did not repair
its output, bisect its deletions or silently substitute our own transform.

Batteries fails with application/type-class errors in `List.traverse` and an
unknown `Subperm` in retained notation. The edited file contains a dangling
`~ l₁ ∧ l <+ l₂` fragment where the deleted declaration had been. zeta23 leaves a
bare `#{i | hA.eigenvalues i < 0}` after deleting `negIndex`, yielding
`unexpected token '#'`; other failures include missing `ThmTracesHypE`, `W1.deriv`,
tactic quotation references `pf_smul_c` / `c_smul_pf` / `smul_pf`, and
`Taper.autocorr_even'`. These are observed transform/reference failures; no
kernel acceptance is claimed. The failed output builds took 0.614 and 480.946
seconds respectively. Analysis exit code 1 is the tool's documented finding
convention, not by itself a crash.

The tool sets differ. On zeta23, 459 names overlap, 63 are leaner-only, and 36
are proof-reducer-only. On Batteries, five overlap, 58 are leaner-only, and eight
accepted names are proof-reducer-only. All 63 leaner Batteries findings also
appear in `#show_unused`. The machine-readable evidence includes complete name
sets and examples; no one-way overlap is interpreted as a verified saving.

## Time and memory

| Corpus | leaner analysis peak RSS | leaner deletion peak RSS | Failed output-build peak RSS | `#show_unused` peak RSS |
|---|---:|---:|---:|---:|
| Batteries | 475,168,768 B | 483,033,088 B | 370,081,792 B | 534,675,456 B |
| zeta23 | 6,497,878,016 B | 6,558,121,984 B | 18,268,340,224 B | 6,422,872,064 B |

The analysis column excludes tool compilation, baseline compilation, APFS copying,
and the subsequent deletion/rebuild. Batteries `#show_unused` including its first
helper compilation took 3.474 seconds; zeta23 took 88.500 seconds. Our prior
end-to-end accepted runs took 1,668.981 seconds for Batteries and 32,789.833 seconds
for zeta23, with peaks 1,907,736,576 and 19,268,698,112 bytes, and 18 / 543 recorded
withdrawals respectively. Those totals include baseline/cache work, gated
rebuilds, recovery and operator waits; they are not directly comparable to a
warm read-only analysis. The original runs needed one and two operator
interventions, already documented in the validation report. No competing-tool
algorithm or corpus was hand-corrected in this measurement.

## Reproduction

Use an APFS copy of the retained **unpruned module-closure baseline**, with its
matching dependencies and compiled data. Set `SDK`, `LEANER`, `COPY`, and
`TARGETS` to the matching compiler distribution, pinned tool checkout, disposable
baseline copy and comma-separated original target names. Tool build and analysis:

```sh
export PATH="$SDK/bin:$PATH"
export LEAN_SYSROOT="$SDK"
(cd "$LEANER" && lake --keep-toolchain build)
(cd "$COPY" && lake env "$LEANER/.lake/build/bin/leaner" weed \
  --theorems --entry-points "$TARGETS" --json . > leaner.json)
# A finding returns status 1. Keep that JSON before requesting deletion.
(cd "$COPY" && lake env "$LEANER/.lake/build/bin/leaner" weed \
  --theorems --entry-points "$TARGETS" --delete .)
(cd "$COPY" && lake --keep-toolchain build +TARGET_MODULE)
```

For `#show_unused`, use a separate private copy. Import
`Batteries.Tactic.ShowUnused` in the target owner file (after its `module` header,
if present), append `#show_unused` followed by the space-separated fully
qualified targets, then run `lake env lean --json TARGET_FILE.lean`. Do not append
it to an unrelated importer: that would examine a different file's declarations.
The control command itself is not a patch generator.

[Machine-readable counts, complete overlaps, target list and receipt hashes](evidence/comparison-2026-12-10.json)
are part of this repository. All raw logs and failed outputs remain retained.

## Recall measurement (Phase B; incomplete)

The current run schedules these tests after the v0.3.0 gate work. That release
may precede recall measurement, with this limitation stated; no recall result
is inferred from the existing accepted sets.

The [frozen test pool](evidence/v03-leaner-only-recall-pool.json) contains the
original 63 leaner-only zeta23 names and 58 Batteries names. It is not replaced
by a smaller disagreement set after improving our implementation. Two Batteries
names, `List.transpose` and `List.toChunks`, were removed by the prior-policy
merged kernel-gated result; they were misses of the published path. Neither
that coverage nor the six previously covered zeta names is acceptance under
revision4. Its compiler validation is blocked, so no current-policy probe has
started and all original name denominators remain intact. Of the 121 names, 120 currently map to unique source commands.
The remaining zeta23 name is the named tactic syntax
`Mathlib.Tactic.LinearCombinationPrime.AdditiveCombination`; its source is
identified, but its source-command mapping needs certification before a probe.
It remains in the denominator and is not classified as a gate failure.

Each name will be tested individually or in a documented dependency-safe
source-command group, together with the already accepted removals. Only a
passing source build, exact planned source/unknown inventory, stock kernel
replay, axiom audit and exact target statements count as an accepted removal.
Every failure will retain its exact evidence and cause; an unmapped, skipped or
budget-withdrawn case remains untested. General causes will be fixed with a
regression and rerun. Group results will identify inseparable source commands,
additional generated-family records, and any dependent source commands.

Report source-command precision as accepted commands / proposed commands.
Report the recall estimate using the named disagreement pool, with completed
tests and unresolved cases visible, separately for the published and final
paths. Neither number establishes project-wide complete recall. The README and
technical report keep these metrics beside savings and matched cold/cold and
warm/warm timing tables. No speedup multiple is claimed before those measured
tables exist.

## Deferred comparisons

`kim-em/lean-minimizer` is not part of this comparison run: it targets
single-file bug reproductions, a different preservation objective. No result
from it is claimed. The phase-B update will report recall and `lake shake`
measurements separately.


## Independent import experiment (Phase B; partial)

With current-gate validation blocked, `lake shake` is measured separately on
APFS copies of retained prior-policy trimmed outputs. An import edit or building
output here is not a new proof-reducer gate receipt. Builds measure incremental
work on an already compiled output; no clean-build speedup is inferred.

On Batteries/Lean4.35.0 the unchanged output built in 0.938s. `lake shake --fix`
then returned “only works with `module`s currently” after 2.996s, before edits.
No import reduction or post-edit build result is claimed, and the sources were
not converted to evade the tool's limitation.
[Input scope and receipt hashes](evidence/unattended-B2-Batteries-shake-unsupported.json).
The other experiments are also terminal:

| Retained prior-policy output / pin | Unchanged incremental build | Shake | Post-edit build | Finding |
|---|---:|---:|---:|---|
| Batteries / 4.35.0 | 0.938s | 2.996s | not run | Unsupported module format |
| SardMoreira / 4.36.0 | 52.715s | 219.232s | 91.523s, failed | Import edits did not preserve a building project |
| zeta23 / 4.33.0-rc2 | 34.438s | 132.767s | not run | Unsupported module format |

SardMoreira changed 23 files and expanded raw import lines from 96 to 844.
Its rebuild reported missing `CategoryTheory.types_congr_hom` (private import
visibility) and `measurableEquiv_symm_apply`, among other errors. This is not an
accepted import reduction. No competing-tool repair or source conversion was
applied. zeta23 returned the same module-format error as Batteries.
[SardMoreira receipts and before/after hashes](evidence/unattended-B2-SardMoreira-shake-final.json),
[zeta23 receipts](evidence/unattended-B2-zeta23-shake-final.json).
All inputs, failures and clone setup corrections are retained; no current-policy
proof-reducer gate or clean-build speedup is inferred. `--shake` is not added.
