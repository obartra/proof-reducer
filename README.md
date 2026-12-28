# proof-reducer

Extract a Lean 4 project for selected theorems or generate patches against the original checkout. `trim` checks the result with Lean’s kernel. `report` lists possible deletions. `split` makes a patch for projects that are too large to build. All three leave your checkout unchanged.

[Quickstart](https://obartra.github.io/proof-reducer/docs/) · [CLI reference](https://obartra.github.io/proof-reducer/reference/) · [Benchmarks](https://obartra.github.io/proof-reducer/benchmarks/) · [Verification](https://obartra.github.io/proof-reducer/verification/) · [Changelog](CHANGELOG.md)

## Install and commands

On macOS or Linux, use Python 3.11+, Git, curl and tar with zstd support. Check your project's `lean-toolchain` against the [supported Lean versions](https://obartra.github.io/proof-reducer/reference/compatibility/). The tool downloads the matching compiler and checks its hash. Lean 4.34.0-rc2 supports the [kernel tier](docs/GATE.md#stock-replay-scope-by-lean-version) only.

```sh
python3 -m venv .venv &&
. .venv/bin/activate &&
git clone --branch v0.8.1 https://github.com/obartra/proof-reducer.git &&
python3 -m pip install ./proof-reducer &&
proof-reducer --help
```

Only run this on projects you trust. Lake can execute project code. Allow tens of minutes for a small project and hours for a large one. The [disk checks](docs/METHOD.md#bounded-disk-use) require at least 15 GB free on internal storage or 60 GB on external storage, plus shutdown reserves.

Choose targets from the project's README, paper summary and statement files. Repeat `--target` for each result to preserve. An unreferenced theorem may itself be a deliverable. The `extract` report counts proposed theorems with no recorded callers and lists their names in `unused_theorems` in `report.json`.

### Try it on Batteries

This example keeps the theorem `List.headD_eq_head?` at a specific Batteries commit. Use a fresh output path.

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5 \
  --target 'List.headD_eq_head?' --out ./batteries-trimmed
```

After **kernel tier passed**, open `./batteries-trimmed` to inspect the Lean project. Keep the sibling directory `./batteries-trimmed.proof-reducer` alongside it. It contains the run record, including `report.md` and `report.json`. With Lake installed, you can rebuild the result with `(cd ./batteries-trimmed && lake build)`.

### Work on your own project

Replace `./project` with the Lake project directory and `Namespace.main` with a fully qualified declaration name. Repeat `--target` for each theorem you want to keep.

| Goal | Command | What you get |
| --- | --- | --- |
| Review possible deletions | `report` | A checked baseline and a list of candidates in `review/report.md` and `review/report.json`. Individual deletions are unverified. |
| Make a large proof buildable | `split` | A patch that cuts the files one module imports. It takes seconds and doesn't build anything. Build the module to check it. |
| Inspect an existing build | `report --fast` | Candidates from compiled artifacts. No build, freshness check or kernel replay. |
| Share a proof | `trim` | A separate project containing the modules needed for the targets, with checked deletions. |
| Propose changes upstream | `trim --emit-patches` | Patches against a clean Git commit. The original module layout and Lake configuration stay intact. Only the complete applied series is checked. |

```sh
proof-reducer split ./project --module Foo.Main --patch ./split.patch
proof-reducer report ./project --target Namespace.main --out ./review
proof-reducer trim ./project --target Namespace.main --out ./trimmed
proof-reducer trim ./project --target Namespace.main --out ./patched --emit-patches ./patches
```

Each command runs independently. A report is optional. Only use [`split`](docs/SPLIT.md) if the project is too large to build as it is.

- **Protect additional declarations** with `--keep ./keep.txt`. List one fully qualified name per line. The tool also keeps their dependencies.
- **Limit changes to private commands** with `--only internal`. This preserves whole modules and public declarations.
- **Check redundant imports** with `trim --trim-imports`. This adds rebuild work and cannot be combined with `--only internal` or `--slow`.
- **Run a project's dependency setup** with `--lake-update` when its `lake update` hook patches dependencies. Locked revisions must stay the same.
- **Resume an interrupted run** by repeating the same command with `--resume`. Keep the original `--out` path and its sibling state directory, even if the output hasn't appeared yet.

See [configuration](https://obartra.github.io/proof-reducer/docs/configuration/) for resource limits, caching and monorepos.

### Choosing what to remove

Project output defaults to `extract` and patches default to `cleanup`. Preview a patch selection with `report --profile cleanup`. See the [v0.8.1 patch guide](https://obartra.github.io/proof-reducer/v/0.8.1/docs/patches/) for examples.

## Automation

Pin the [v0.8.1 CLI metadata](https://obartra.github.io/proof-reducer/v/0.8.1/cli.json) alongside the executable. Read the [CI guide](https://obartra.github.io/proof-reducer/docs/automation/) before relying on a receipt. A completed report can still contain unverified proposals.

[JSON schemas](https://obartra.github.io/proof-reducer/reference/machine/) · [Output fields](https://obartra.github.io/proof-reducer/reference/outputs/report-json/) · [Exit codes](https://obartra.github.io/proof-reducer/reference/exit-codes/) · [Agent index](https://obartra.github.io/proof-reducer/llms.txt)

## Gate checks

A successful `trim` builds the result, replays it with Lean's stock kernel, audits axioms and compares the target statements exactly. It also checks that the root project's computational definitions and helpers used by the targets retain their types and bodies. Proof terms can differ under the [proof-irrelevance policy](docs/GATE.md). The body comparison excludes pinned dependencies.

If you're reviewing someone else's result, start with a trusted copy of the original statement. The [verification guide](https://obartra.github.io/proof-reducer/verification/) explains how to check it and what the independent Comparator adds.

## Results

For the Batteries `extract` run targeting `List.headD_eq_head?` (for this theorem only), declaration removal saved 2,700 of 7,719 tokens within the target’s import closure. Module extraction kept one of 270 project modules. Those are separate steps. Other targets may need every declaration in the files they use.

[Reproduction pins and results](docs/RESULTS.md) · [Declaration counts](docs/releases/v0.5.0.md) · [Import counts](docs/releases/v0.5.1.md) · [Timings](docs/PERFORMANCE.md) · [Missed candidates](docs/RECALL.md)

## Status and limits

A reduced package may omit public declarations used by downstream clients. Test those clients separately. The result need not be minimal.

Lean syntax, attributes, instances and initialization can make apparently unused code necessary. The tool keeps uncertain cases and restores changes that fail checks. A short time budget can also leave candidates untested. Zero removals alone tells you little about whether the code is necessary.

[Method](docs/METHOD.md) · [Comparison with other tools](docs/COMPARISON.md) · [Technical report](docs/REPORT.md) · [Experimental modes](docs/EFFECTIVENESS.md)

## Cite

Cite the version and result ID you used. See [CITATION.cff](CITATION.cff) and the [evidence guide](https://obartra.github.io/proof-reducer/benchmarks/sardmoreira/#cite-a-result).

## Author

Created and maintained by [Oscar Bartra](https://github.com/obartra).

## License

[Apache License 2.0](LICENSE), with [NOTICE](NOTICE) for attributions. Corpus projects and dependencies retain their own licenses; this repository does not relicense them.

## Acknowledgments

proof-reducer is independent of Anthropic, OpenAI and the Lean FRO. It uses Lean, Mathlib, Batteries, stock kernel replay and independent Comparator tooling, and draws on source-mapping and unused-declaration work including leaner and `#show_unused`. Corpus maintainers supplied the projects measured here; measurement is not their endorsement.
