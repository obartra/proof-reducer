# proof-reducer

Given a Lean 4 project and one or more theorems, `proof-reducer` builds a smaller project that still proves them. It leaves your checkout untouched. You can also ask for a list of possible deletions or a patch series for the original repository.

Use it to share a proof with fewer files or review which declarations a project needs. It can remove public declarations that other projects use. It keeps the targets you name and makes no claim that the result is the smallest possible proof.

[Website](https://obartra.github.io/proof-reducer/) · [Commands](https://obartra.github.io/proof-reducer/commands.html) · [Verify a result](https://obartra.github.io/proof-reducer/verify.html) · [Changelog](CHANGELOG.md)

## Install and commands

On macOS or Linux, use Python 3.11+, Git, curl and tar with zstd support. Check your project's `lean-toolchain` against the [supported Lean versions](https://obartra.github.io/proof-reducer/pins.html). The tool downloads the matching compiler and checks its hash.

```sh
python3 -m venv .venv &&
. .venv/bin/activate &&
git clone --branch v0.5.1 https://github.com/obartra/proof-reducer.git &&
python3 -m pip install ./proof-reducer &&
proof-reducer --help
```

Only run this on projects you trust. Lake can execute project code. Allow tens of minutes for a small project and hours for a large one. The [disk checks](docs/METHOD.md#bounded-disk-use) require at least 15 GB free on internal storage or 60 GB on external storage, plus shutdown reserves.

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
| Inspect an existing build | `report --fast` | Candidates from compiled artifacts. No build, freshness check or kernel replay. |
| Share a proof | `trim` | A separate project containing the modules needed for the targets, with checked deletions. |
| Propose changes upstream | `trim --emit-patches` | Patches against a clean Git commit. The original module layout and Lake configuration stay intact. Only the complete applied series is checked. |

```sh
proof-reducer report ./project --target Namespace.main --out ./review
proof-reducer trim ./project --target Namespace.main --out ./trimmed
proof-reducer trim ./project --target Namespace.main --out ./patched --emit-patches ./patches
```

Each command runs independently. A report is optional.

### Choosing what to remove

Project output and reports default to `--profile extract`. Patch output defaults to `--profile cleanup`. Preview a patch selection with the same profile and options.

```sh
proof-reducer report ./project --target Namespace.main --out ./review --profile cleanup
proof-reducer trim ./project --target Namespace.main --out ./patched --emit-patches ./patches --include Namespace.helper
```

- **Extract** considers all eligible unused declarations. Patch output still preserves the module layout.
- **Cleanup** selects only eligible members of numbered families. At least 20 distinct mapped source names in the project must have the same fully qualified name after replacing each run of digits with a placeholder. Used members count toward 20. The generated label describes this pattern, without implying how the code was written.
- **Maintainer’s choice** lists the remaining unused declarations. Repeat `--include` with exact declaration or module names to opt them into cleanup. References from retained code and all ordinary protections still apply. Use `--profile extract` with the legacy slow path or explicit import trimming.
- Both reports group candidates as generated or other. A quoted line from a README, docs or Lean module documentation marks a textual mention of the name or module. This label never changes selection. Report candidates are unverified until the complete trim passes.
- Commit `.proof-reducer-keep` at the project root to preserve names on every run. Its entries are combined with `--keep` and take priority over includes. Use `--timings` to record phase measurements. The original bare `--profile` switch still records timings.

- **Protect additional declarations** with `--keep ./keep.txt`. List one fully qualified name per line. The tool also keeps their dependencies.
- **Limit changes to private commands** with `--only internal`. This preserves whole modules and public declarations.
- **Check redundant imports** with `trim --trim-imports`. This adds rebuild work and cannot be combined with `--only internal` or `--slow`.
- **Resume an interrupted run** by repeating the same command with `--resume`. Keep the original `--out` path and its sibling state directory, even if the output hasn't appeared yet.

See [configuration](https://obartra.github.io/proof-reducer/configuration.html) for resource limits, caching and monorepos.

## Gate checks

A successful `trim` builds the result, replays it with Lean's stock kernel, audits axioms and compares the target statements exactly. It also checks that the root project's computational definitions and helpers used by the targets retain their types and bodies. Proof terms can differ under the [proof-irrelevance policy](docs/GATE.md). The body comparison excludes pinned dependencies.

If you're reviewing someone else's result, start with a trusted copy of the original statement. The [verification guide](https://obartra.github.io/proof-reducer/verify.html) explains how to check it and what the independent Comparator adds.

## Results

In the Batteries `extract` run, declaration removal saved 2,700 of 7,719 tokens within the target’s import closure. Module extraction kept one of 270 project modules. Those are separate steps. Other targets may need every declaration in the files they use.

[Reproduction pins and results](docs/RESULTS.md) · [Declaration counts](docs/releases/v0.5.0.md) · [Import counts](docs/releases/v0.5.1.md) · [Timings](docs/PERFORMANCE.md) · [Missed candidates](docs/RECALL.md)

## Status and limits

Lean syntax, attributes, instances and initialization can make apparently unused code necessary. The tool keeps uncertain cases and restores changes that fail checks. A short time budget can also leave candidates untested. Zero removals alone tells you little about whether the code is necessary.

[Method](docs/METHOD.md) · [Comparison with other tools](docs/COMPARISON.md) · [Technical report](docs/REPORT.md) · [Experimental modes](docs/EFFECTIVENESS.md)

## Cite

Cite the version and result ID you used. See [CITATION.cff](CITATION.cff) and the [evidence guide](https://obartra.github.io/proof-reducer/showcase.html#cite-a-result).

## Author

Created and maintained by [Oscar Bartra](https://github.com/obartra).

## License

[Apache License 2.0](LICENSE), with [NOTICE](NOTICE) for attributions. Corpus projects and dependencies retain their own licenses; this repository does not relicense them.

## Acknowledgments

proof-reducer is independent of Anthropic, OpenAI and the Lean FRO. It uses Lean, Mathlib, Batteries, stock kernel replay and independent Comparator tooling, and draws on source-mapping and unused-declaration work including leaner and `#show_unused`. Corpus maintainers supplied the projects measured here; measurement is not their endorsement.
