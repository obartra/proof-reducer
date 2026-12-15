# proof-reducer

`proof-reducer` extracts the verified minimum a target theorem depends on, under conservative pruning rules, into a separate Lean 4 project or a reviewable patch series.
It does not rewrite proofs or establish global minimality, and supports the compiler pins below rather than every Lean 4 release.

## Results

Files, nonblank non-comment lines and LeanLean tokens count root-package source, excluding dependencies. Module extraction and declaration pruning have different denominators. IDs remain stable; [results and reproduction pins](docs/RESULTS.md) link each ID to a release evidence bundle.

| ID / corpus | Step | Files before → after | Lines before → after | Tokens before → after | Tier / pin |
|---|---|---:|---:|---:|---|
| R001 openai/math Nonvanishing | Module extraction | 189,309 → 2,924 | 27,659,537 → 441,096 | 437,103,926 → 5,842,590 | kernel; `3344da59`, Lean 4.34.1 |
| R001 openai/math Nonvanishing | Closure declarations | 2,924 → 2,924 | 441,096 → 338,757 | 5,842,590 → 4,268,818 (−26.9%) | kernel; same pin |
| R002 readable GRH | Closure declarations | 803 → 803 | 299,902 → 298,537 | 4,512,645 → 4,492,258 (−0.45%) | kernel; `72fead10`, Lean 4.35.0 |
| R003 Anthropic zeta23 | Closure declarations | 190 → 190 | 48,950 → 43,809 | 677,650 → 605,192 (−10.69%) | kernel; `6bb031d7`, Lean 4.33.0-rc2 |
| R004 DeepMind symbolic security | Module extraction | 7,479 → 67 | 4,809,582 → 17,705 | 63,035,047 → 205,365 | kernel; `72cffaef`, Lean 4.35.0 |
| R004 DeepMind symbolic security | Closure declarations | 67 → 67 | 17,705 → 17,705 | 205,365 → 205,365 (0%) | kernel; `72cffaef`, Lean 4.35.0 |
| R005 Batteries human control | Module extraction | 270 → 1 | 20,548 → 495 | 229,700 → 7,719 | kernel; `66e46918`, Lean 4.35.0 |
| R005 Batteries human control | Closure declarations | 1 → 1 | 495 → 453 | 7,719 → 7,010 (−9.19%) | kernel; `66e46918`, Lean 4.35.0 |
| R006 original RH archive | Module measurement only | 17,777 outside-cone modules | 1,271,622 outside-cone lines | 19,809,807 outside-cone tokens (8.35%) | upper bound, no removal gate; Lean 4.33.1 |
| R007 original RH archive A005 | Root-package component removal | −71 | −4,534 | −74,838 | rebuilt-kernel; Lean 4.33.1 |
| R010 SardMoreira outreach | Whole-package patch mode | 23 → 23 | 3,823 → 3,247 | 43,385 → 36,148 (−16.68%) | kernel; `2786449d`, Lean 4.36.0 |
| R010 SardMoreira outreach | Closure within the same patches | 19 → 19 | 3,513 → 3,128 | 40,239 → 35,374 (−12.09%) | kernel; `2786449d`, Lean 4.36.0 |
| R011 community RH outreach | Baseline did not complete | unavailable | unavailable | unavailable | no gate; `ad8a6291`, Lean 4.37.0-rc1 |

The v0.3 evaluation below is experimental and separate from those released
results. These measurements used the earlier kernel policy; revalidation under
the new target-dependency body-identity policy is in progress. Precision counts source commands accepted by every gate divided by
source commands proposed by the same frozen analysis. It is not a claim that
all dead code was found. Recall testing uses the frozen leaner-only name sets;
its estimate will cover that disagreement pool, not the entire project.

| Experimental corpus | Closure tokens saved | Precision: accepted / candidates | Leaner-only recall test |
| --- | ---: | ---: | --- |
| Batteries | 940 / 7,719 (12.18%) | 13 / 13 commands | Pending: 2 of 58 names already covered by the new gated result; 56 remain to test |
| SardMoreira | 5,070 / 40,239 (12.60%) | 69 / 69 commands | Not in the requested recall pool |
| zeta23 | 72,914 / 677,650 (10.76%) | 502 / 502 commands | Pending: 6 of 63 names already covered by the new gated result; 57 remain to test |

SardMoreira's experimental patch result also preserves all 23 root-package
files: whole-package lines 3,823 → 3,235 and tokens 43,385 → 35,943
(7,442 saved, 17.15%). Its 19-file closure has lines 3,513 → 3,116 and
tokens 40,239 → 35,169 (5,070 saved, 12.60%). These counts use the earlier
kernel policy. [Both scopes and the fixed counter](docs/evidence/unattended-sard-source-scope-metrics.json).

The current gate is revision 6, following Os's proof-irrelevance decision.
Exact type/body identity covers root-package target dependencies and helpers
whose types are not propositions. Proof declarations may change type, body or
owner, or disappear, only with kernel proposition certificates for every
present side. Data definitions, data instances and their computational helpers
remain exact. Pinned dependencies are outside the body-hash domain; stock
replay, the full axiom audit and exact target statements remain mandatory.
Nine revision-6 component methods now pass on every one of the five pins,
including isolated duplicate-name environments and data-change rejection.
Batteries validation accepts all 13 planned source-command removals.
SardMoreira accepts all 69 original commands, including independently checked
emitted patches. These confirm the scoped savings above under the current policy.
Zeta23 is resource-incomplete: five-worker replay hit the memory guard;
scheduling corrections consumed the original clock and the shared growth cap
prevented the final corrected retry. No current Zeta gate or actual one-worker
memory failure is claimed. Earlier-policy receipts retain their original scope.
All five public kernel jobs, pure checks and the full-tier Comparator fixture
pass on the release code, including the default entrypoint and independent
contexts. [Release validation and limitations](docs/releases/v0.3.0.md),
[five-pin controls](docs/evidence/unattended-takeover-five-pin-context-controls.json),
[Batteries kernel result](docs/evidence/unattended-v3-R1-Batteries-kernel-pass.json),
and [Sard kernel/patch result](docs/evidence/unattended-v3-R1-SardMoreira-kernel-patch-pass.json).

The [recall pool](docs/evidence/v03-leaner-only-recall-pool.json) preserves all
121 names, including unmapped cases. Passes, gate failures and untested cases
will be reported separately. Recall and the remaining
[matched cold/cold and warm/warm timings](#install-and-commands) are incomplete
Phase B measurements; v0.3.0 may ship with that limitation stated.
No speedup multiple is claimed before those paired timings exist.

Savings varied more by project than by author in these measurements: reported declaration savings were 0–27% for AI-written projects and 9–17% for human-written projects. Each percentage uses the closure or whole-package scope shown in its result row; these small samples and different scopes are not an author-effect estimate. SardMoreira is a second, mid-size human control alongside Batteries. These descriptive ranges do not support an AI-specific saving claim. Large additional reductions in dependency-heavy proofs need proof rewriting, which this command does not do. Experimental Stage 2 folding results R008–R009 are reported separately and are not part of `trim`.

The RH 8.35% is a source-constant module-token upper bound, not accepted dead-code removal: namespace and elaboration dependencies can reduce it. A005 passed every rebuilt-module gate, but unchanged-module baseline replay is pending (8,171/146,440 modules when paused). No archive result is at kernel tier. [All results, including failed outreach](docs/RESULTS.md).

The original archive work is retired permanently; its raw checkpoints were erased after approval. Published evidence remains. The [community RH rerun](docs/outreach/riemann-hypothesis-rerun-2026-12-11.md) built its sources and passed the axiom audit, then stopped during kernel replay after the external-volume identity query timed out. It produced no verified removals or patches.

## Install and commands

macOS or Linux, Python 3.11+, Git, curl and tar with zstd support are required. Install from a checkout; no package-index release is required:

```sh
git clone https://github.com/obartra/proof-reducer.git
cd proof-reducer
python3 -m pip install .
# Or use ./proof-reducer, with PROOF_REDUCER_PYTHON if needed.
```

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
proof-reducer report ./project --target Namespace.main --out ./review
proof-reducer trim ./project --target Namespace.main --out ./trimmed   --keep ./keep.txt --emit-patches ./patches
```

`trim` never edits the input. It fetches dependencies and caches, builds a private baseline, extracts the module closure, runs the Stage 1 sweep and source-reference passes with bisect/restore, and gates the emitted project. Run `lake build` in the output. For example:

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5   --target 'List.headD_eq_head?' --out /work/batteries-trimmed
```

`report` writes Markdown and JSON candidates with names, file, line range, kind and the compiled/source-reference reason. It builds and checks the baseline but does not test deletion of every candidate. A report candidate is not an accepted removal.

Reports include source-command categories: explicit private/internal commands,
non-private lemmas, non-private definitions, examples, diagnostic commands and
unknown syntax. Counts cover authenticated mapped commands; zero examples does
not assert there are no unmapped examples. Names such as `_helper` do not make a
public source command internal.

```sh
proof-reducer report ./already-built-project --target Namespace.main --out ./internal-review --fast --only internal
proof-reducer trim ./project --target Namespace.main --out ./trimmed --only internal
```

`--only internal` keeps public commands and whole modules, including private
callees still referenced by kept commands. It uses the merged planner and is
incompatible with `--slow`. Unknown wrappers stay retained. This new filter has
analysis-fixture and pure-test coverage; current full kernel validation remains
blocked, so no new internal-only patch is presented as accepted.


The merged candidate path is the `trim` default for v0.3.0. Its default entrypoint,
independent-module audit and all five compiler pins pass public kernel fixtures.
SardMoreira accepts the original 69-command plan and both emitted patches.
Zeta23 remains incomplete due to resource limits; it has no current gate claim.
See the [v0.3.0 release notes](docs/releases/v0.3.0.md). The original path remains available explicitly:

```sh
proof-reducer report ./already-built-project --target Namespace.main --out ./review --fast
proof-reducer trim ./project --target Namespace.main --out ./trimmed --merged
proof-reducer trim ./project --target Namespace.main --out ./trimmed --slow
```

`report --fast` reads existing compiled data and `.ilean` references. It does not
build the project, fetch project caches, or run a kernel gate; its output says
**candidates, not verified**. Build the input first. Missing compiled targets
fail instead of starting a build. Compiled-data freshness is not certified.
`--merged` combines source and compiled dependencies before testing one candidate;
its subtraction replay is a planning check, followed by every final gate.
`--slow` retains the original sweep/reference pipeline. An explicit
`--baseline-from /work/previous.proof-reducer/passes/baseline-01` reuses a retained
kernel-gated baseline only when source, manifest, compiler and targets match;
warm timings using this option are reported separately from fresh baseline runs.
Patch mode preserves the input module layout and Lake configuration; its
fully applied patch series passes a separate final gate.

The current slow path is not the v0.2 release. Remaining timing comparisons of
the current slow and merged paths are pending. They will use
the same corpus pin, targets, patch mode, parallelism and memory limit:

| Corpus | Condition | Original `--slow` | Merged path | Included work |
| --- | --- | --- | --- | --- |
| SardMoreira | Cold, incomplete pair | 9,785.747 s | Stopped before gate | Dedicated empty root build/cache; shared SDK/dependencies excluded; OS page cache uncontrolled |
| SardMoreira | Warm | 4,642.145 s | 809.034 s | Same verified baseline and byte-identical cache seeds; baseline build/replay excluded |
| zeta23 | Cold | Pending | Pending | Empty dedicated caches; dependency fetch, baseline build and every gate |
| zeta23 | Warm | Pending | Pending | Same verified baseline and byte-identical cache seeds; baseline build/replay excluded |

The completed SardMoreira warm pair accepted the same 69 source commands and
produced byte-identical two-patch series. Both final projects and fully applied
patch series passed kernel tier. Source, targets, limits and initial cache seed
match. [Paired receipts](docs/evidence/v03-SardMoreira-matched-warm-2150.json).
Cold/cold measurements and the zeta23 pairs remain pending; no speedup multiple
is stated.

One run is scheduled for each corpus/path/warm-or-cold trim cell. Duplicate
full-report measurements are cancelled. Zeta23's original cold run is capped
at 12 hours and will be reported as a stopped-time lower bound if it times out;
a timeout is not a kernel acceptance. No repeat is planned unless a result
shows a documented anomaly.

Compiler installation is shared and excluded from both conditions. OS file-cache
state is uncontrolled. The current merged-only retained-baseline trials are
diagnostic measurements, not speedup comparisons with historical full runs.
`report --fast` is measured separately because it requires compiled input and
performs no build or gate.


Analysis-only `report --fast` measurements are complete. Cold here means an empty
analysis cache on an already compiled input, not a fresh project build. Both
conditions read the same source and compiled artifacts. No source rebuild,
baseline verification or candidate gate ran in these four commands.

| Corpus | Cold analysis cache | Warm analysis cache | Candidates | Accepted by published path | Accepted by merged v3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SardMoreira | 201.061 s | 106.534 s | 69 commands | 68 / 69 | 69 / 69 |
| zeta23 | 400.074 s | 317.436 s | 502 commands | 495 / 502 | 502 / 502 |

Times are outer command wall times; cache preparation is excluded. Acceptance
is exact source-command-span overlap with independently kernel-gated deletion
sets, not a gate performed by `--fast`. All cold/warm candidate spans match.
A candidate absent from the published result is not thereby proved necessary.
The historical merged result accepted those additional commands under its recorded
policy. These finite samples do not establish current recall; the separate
leaner-only cause tracing and Zeta gate tests remain incomplete.

[Timing and precision receipts](docs/evidence/v03-fast-report-timings-2050.json).

`--emit-patches` requires a clean committed Git input. It preserves the original module layout and Lake configuration, disabling module extraction. Each directory gets a patch that individually applies to the input commit. The complete series is applied to a private copy and kernel-gated before publication to the requested local patch directory. Arbitrary subsets are not gate claims. Nothing is submitted upstream.

`--keep` accepts exact fully qualified declaration names, one per line, with blank lines and `#` comments. Their compiled dependencies are protected too. Unknown names fail. Repeat `--target` for multiple targets; use `--subdir` for a monorepo. Git inputs require a hexadecimal commit.

Both the output and its sibling `<out>.proof-reducer` state directory must be kept. Reports record per-pass counts, restores, provenance, gate results, time and RSS. Repeat the same command with `--resume` after interruption; checkpoints bind input, arguments and artifact hashes. Defaults are 12 hours and machine-derived parallelism/memory; overrides include `--jobs`, `--memory-gib` (maximum 36), `--max-seconds`, `--build-growth-bytes` and `--toolchain-dir`.

The storage controls below are on `main`; the v0.2.0 tag is unchanged.
Install from `@main` to use them. Use one stable `--cache-dir` for repeated runs; caches are isolated by compiler
pin and build identity. Matching verified baselines are COW-cloned on APFS;
the new run repeats every baseline gate. `--max-run-bytes` defaults to a conservative 100 GB cap on
real volume free-space loss, including shared caches and other writers. The cap
and its measurements appear in `report.json`; APFS clone sizes are not summed.
The baseline has a cumulative six-hour limit. Finished scratch is retained unless
`--erase-finished-scratch` explicitly authorizes cleanup of unpublished build
payload. Sources, setup state, caches and records remain protected. See
[disk policy](docs/METHOD.md#bounded-disk-use).

Expect minutes for fixtures, tens of minutes for small corpora, and hours for larger closures: the Batteries validation took 28 minutes including maintenance, zeta23 9.1 hours and up to 18 GiB RSS. The tool reserves rebuild and final-gate time; short budgets can withdraw every proposal without testing it. That is not evidence that no declaration is removable. Cache misses can require a large source build. Projects and Lake hooks are trusted executable inputs.

Supported compiler pins: **4.33.0-rc2 (release candidate)**, 4.33.0, 4.33.1, 4.34.1, 4.35.0, 4.36.0 and **4.37.0-rc1 (release candidate)**. Unsupported versions fail before copying/building. Official SDK downloads are SHA-256 checked and compiler commits are pinned. Newer-pin support is for Stage 1, not the experimental Stage 2 tools. A new pin adds official commit/download hashes to the shared `CompilerSpec` interface, certifies the native/stock replay and `.ilean` codec, and adds a separate kernel CI job. ABI changes belong in protocol implementations, not corpus-specific adapters.

## Gate checks

| Tier | Checks | Claim |
|---|---|---|
| report / measurement | Baseline checks when completed; static compiled/source reference analysis | Diagnostic candidates or upper bounds, no candidate acceptance |
| kernel (historically called accepted kernel) | Build, stock kernel replay, allowed-axiom audit, exact target-statement diff; source/unknown inventory exact; mapped generated changes recorded | The emitted candidate passed these checks |
| rebuilt-kernel (archive only) | Every rebuilt module built and replayed, axiom audit and exact target-statement diff; pinned unchanged artifacts reused | Full replay of unchanged modules is pending |
| full | Kernel checks plus independent Comparator on a supported configured challenge | Claimed only when its receipt passes; public fixtures cover 4.34.1 and 4.35.0 |

`trim` prints **kernel**, not full. Mapped compiler-generated helper appearances, disappearances and owner changes are audited, not silently treated as source edits. Unknown records and authored anchors stay exact. See [gate policy](docs/GATE.md) and [method](docs/METHOD.md).

## Status and limits

Conservative instances, attributes, syntax, initialization and unmapped commands remain protected. `.ilean` constant references do not capture all namespace opens or elaboration effects; the build gate may restore statically eligible deletions. The method does not claim library API preservation for arbitrary non-target clients. [Comparison](docs/COMPARISON.md) and [technical report](docs/REPORT.md) include failures and scope limits.

Production floors are 15 GB internal / 60 GB external plus shutdown reserves, with a 36 GiB RSS hard limit. Long external runs bind their volume identity and fail closed on disconnect. Estimated writes must fit before copy, build and export. APFS allocated folder sizes double-count shared clone blocks and do not measure reclaimable space. [History and approved disk cleanup](docs/history/README.md).

On macOS, the memory guard also bounds the owned processes' committed physical
footprint, including paged memory, using the same `--memory-gib` budget. External
temporary files do not redirect macOS swap. Reports record both memory measures.

## Cite

Cite the version and result ID used. Machine-readable metadata is in [CITATION.cff](CITATION.cff); per-result evidence is attached to [v0.2.0](https://github.com/obartra/proof-reducer/releases/tag/v0.2.0). Sanitized evidence keeps original and rendered hashes; compiler artifacts are regenerated from pins rather than bundled.

## License

[Apache License 2.0](LICENSE), with [NOTICE](NOTICE) for attributions. Corpus projects and dependencies retain their own licenses; this repository does not relicense them.

## Acknowledgments

This project is independent of Anthropic, OpenAI and the Lean FRO. An AI coding agent wrote most of the code under the author's review. The work uses Lean, Mathlib, Batteries, stock kernel replay and independent Comparator tooling, and draws on source-mapping and unused-declaration work including leaner and `#show_unused`. Corpus maintainers supplied the projects measured here; measurement is not their endorsement.

Experimental report-only public API proposals are described in [effectiveness modes](docs/EFFECTIVENESS.md). Proposals are separate from gated removals; aggressive trimming is not enabled.
