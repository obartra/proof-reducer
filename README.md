# proof-reducer

Choose the Lean 4 theorems you want to keep. `trim` makes a separate project, removes code it can do without and asks Lean to check the result. Your checkout stays unchanged.

[Quickstart](https://obartra.github.io/proof-reducer/docs/) · [CLI reference](https://obartra.github.io/proof-reducer/reference/) · [Results](https://obartra.github.io/proof-reducer/benchmarks/) · [Changelog](CHANGELOG.md)

## Install and commands

On macOS or Linux, use Python 3.11+, Git, curl and tar with zstd support. Check the [supported Lean versions](https://obartra.github.io/proof-reducer/reference/compatibility/). The tool downloads the matching compiler and checks its hash.

```sh
python3 -m venv .venv &&
. .venv/bin/activate &&
git clone --depth 1 --branch v0.9.0 https://github.com/obartra/proof-reducer.git &&
python3 -m pip install ./proof-reducer &&
proof-reducer --help
```

Only run this on projects you trust. Lake can execute project code. Allow tens of minutes for a small project and hours for a large one. Keep at least 15 GB of disk space free, and more for a large project.

### Try it on Batteries

This keeps `Nat.bisect_true` from a fixed revision of Batteries. It says that a bisection search ends at a number that passes the test. Review the source first and use a fresh output path.

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5 \
  --target Nat.bisect_true --out ./batteries-trimmed
```

The result has 3 files and 78 lines of code. The original has 270 files and 20,548 lines.

When you see **kernel tier passed**, Lean has rechecked the proof and the tool has confirmed that the theorem’s statement matches the original. Open `./batteries-trimmed` to see the project. It points into `./batteries-trimmed.proof-reducer`, which also holds `report.md`. Deleting that folder breaks the link.

### Trim your project

Replace `./project` with your Lake directory. For a theorem called `main` inside `namespace Namespace`, use `Namespace.main`. Repeat `--target` for every result you want to keep. You can also pass a Comparator file to `--target`.

Run the first command for an optional preview, the second for a separate project or the last for patches against a clean Git commit. Each works on its own.

```sh
proof-reducer report ./project --target Namespace.main --out ./review
proof-reducer trim ./project --target Namespace.main --out ./trimmed
proof-reducer trim ./project --target Namespace.main --out ./patched --emit-patches ./patches
```

A report lists possible deletions. Only `trim` checks the result. For patches, that check covers the complete series applied together. If the project is too large to build, try [split](docs/SPLIT.md) first.

## Results

| Project | Kept | Lines of code before | After |
|---|---|---:|---:|
| [MarkoffModP](docs/MARKOFFMODP.md) | 14 theorems | 144,466 | 109,577 |
| [zeta23](docs/ZETA23.md) | 50 theorems | 80,911 | 68,418 |

Every result passed the checks below. The [results page](https://obartra.github.io/proof-reducer/benchmarks/) has the rest. `split` cut the files that one theorem on [four exponentials](docs/SPLIT.md) imports from 4,808 to 690.

## What does Lean check?

A successful `trim` builds the result, replays it with Lean's stock kernel, audits axioms and compares the target statements exactly. It also checks that the root project's computational definitions and helpers used by the targets retain their types and bodies. Proof terms can differ under the [proof-irrelevance policy](docs/GATE.md). The body comparison excludes external dependencies.

If you're reviewing someone else's result, start with a trusted copy of the original statement. The [verification guide](https://obartra.github.io/proof-reducer/verification/) explains how to check it and what the independent Comparator adds.

The result may still contain unused code. Projects that import yours may need names that were removed. [Protect those names](https://obartra.github.io/proof-reducer/docs/protect/) and test those projects separately.

[Choose a tool](https://obartra.github.io/proof-reducer/docs/choose/) · [Configuration](https://obartra.github.io/proof-reducer/docs/configuration/) · [Automation](https://obartra.github.io/proof-reducer/docs/automation/)

## Cite

Name the version you used. See [CITATION.cff](CITATION.cff).

## Author

Created and maintained by [Oscar Bartra](https://github.com/obartra).

## License

[Apache License 2.0](LICENSE), with [NOTICE](NOTICE) for attributions. Corpus projects and dependencies retain their own licenses. This repository does not relicense them.

## Acknowledgments

proof-reducer is independent of Anthropic, OpenAI and the Lean FRO. It uses Lean, Mathlib, Batteries, stock kernel replay and independent Comparator tooling, and draws on source-mapping and unused-declaration work including leaner and `#show_unused`. Corpus maintainers supplied the projects measured here. Measurement is not their endorsement.
