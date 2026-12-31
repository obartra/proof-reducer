<div align="center">

<h1>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
  <img src="docs/assets/logo-light.svg" alt="proof-reducer" height="64">
</picture>
</h1>

**Remove code that your Lean 4 theorems don't need. Lean checks the result.**

[![Tests](https://img.shields.io/github/actions/workflow/status/obartra/proof-reducer/stage1-fixtures.yml?branch=main&label=tests)](https://github.com/obartra/proof-reducer/actions/workflows/stage1-fixtures.yml)
[![Release](https://img.shields.io/github/v/release/obartra/proof-reducer?color=006554)](https://github.com/obartra/proof-reducer/releases)
[![License](https://img.shields.io/badge/license-Apache_2.0-006554)](LICENSE)

[Quickstart](https://obartra.github.io/proof-reducer/docs/) · [CLI reference](https://obartra.github.io/proof-reducer/reference/) · [Results](https://obartra.github.io/proof-reducer/benchmarks/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/graph-dark.svg">
  <img src="docs/assets/graph-light.svg" alt="A dependency graph. Code that leads to the target theorem is kept, and the other branches are removed." width="440">
</picture>

</div>

Large Lean projects collect lemmas, definitions and whole files that their main results never use. Name the theorems you care about, and proof-reducer removes code they can do without.

- **Lean checks the result.** The smaller project builds, Lean's kernel rechecks the proofs, and your theorems have exactly the same statements.
- **Your project stays unchanged.** You get a separate project, or patches to review.
- **Little to set up.** Give it a folder or a Git address and the names of your theorems. It downloads the right version of Lean.
- **It helps with huge proofs too.** `split` cuts imports before the first build, so a proof that is too large for your machine may fit.

## Results

| Project | Kept | Lines of code before | After | Removed |
|---|---|---:|---:|---:|
| [Four exponentials](docs/SPLIT.md#results) | 1 theorem | 885,399 | 127,507 | 86% |
| [MarkoffModP](docs/MARKOFFMODP.md) | 14 theorems | 144,466 | 109,577 | 24% |
| [zeta23](docs/ZETA23.md) | 50 theorems | 80,911 | 68,418 | 15% |

Every result passed [the checks below](#what-lean-checks). The first one used `split` and then `trim`. The others used `trim` alone.

How much you save depends on the project. A tidy one has little to remove, such as [this one](docs/AXIOMMATH.md), which lost 12 of 5,051 lines. See [all results](https://obartra.github.io/proof-reducer/benchmarks/) with their time and memory.

## Install

On macOS or Linux, use Python 3.11+, Git, curl and tar with zstd support. Check that your project uses a [supported Lean version](https://obartra.github.io/proof-reducer/reference/compatibility/).

With [uv](https://docs.astral.sh/uv/getting-started/installation/), which also gets Python if you need it:

```sh
uv tool install git+https://github.com/obartra/proof-reducer@v0.10.2
```

<details>
<summary>Without uv</summary>

```sh
python3 -m venv .venv &&
. .venv/bin/activate &&
git clone --depth 1 --branch v0.10.2 https://github.com/obartra/proof-reducer.git &&
python3 -m pip install ./proof-reducer &&
proof-reducer --help
```

</details>

> [!IMPORTANT]
> Only use projects you trust, because building a Lean project can run its code. Keep at least 15 GB of disk space free, and more for a large project. A small project takes a few minutes and a large one can take hours.

## Try it

This example keeps one theorem from [Batteries](https://github.com/leanprover-community/batteries), `Nat.bisect_true`. It says that a bisection search ends at a number that passes the test.

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5 \
  --target Nat.bisect_true --out ./batteries-trimmed
```

Batteries goes from 270 files and 20,548 lines of code to 3 files and 78 lines.

When you see **kernel tier passed**, open `./batteries-trimmed` to see the project. It's a link into the `./batteries-trimmed.proof-reducer` folder, so keep that folder. The report is there too, in `report.md`.

## Use it on your project

**With a `comparator.json` file,** go to your project's folder and run this. It keeps every result that the file lists, and writes the smaller project to a new folder next to yours:

```sh
proof-reducer trim
```

**Without one,** say what to keep. Replace `./project` with the folder that has your Lake project, and `Namespace.main` with the full name of your theorem. Repeat `--target` to keep several.

**Get a smaller project:**

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

**See what looks unused, without removing anything:**

```sh
proof-reducer report ./project --target Namespace.main --out ./review
```

**Get patches for a project you maintain,** starting from a clean Git commit. The check covers all the patches applied together:

```sh
proof-reducer trim ./project --target Namespace.main --out ./patched --emit-patches ./patches
```

Patches remove much less by default. They only take unused code from large groups of numbered names, such as `step_1` to `step_40`. Add `--profile extract` to remove other unused code too.

**Make a very large proof small enough to build:** start with [`split`](docs/SPLIT.md), then run `trim`.

## What Lean checks

When `trim` succeeds:

- the smaller project builds
- Lean's own kernel has checked the proofs again
- your theorems have exactly the same statements as before
- the proofs use only Lean's three standard axioms
- the project's definitions that your theorems use still have the same types and bodies

The [gate policy](docs/GATE.md) has the exact rules. If someone sends you a trimmed proof, the [verification guide](https://obartra.github.io/proof-reducer/verification/) shows how to check it yourself.

### Good to know

- The result may still contain some unused code.
- Projects that import yours may need names that were removed. [Protect those names](https://obartra.github.io/proof-reducer/docs/protect/) and test those projects separately.
- Other tools may suit you better, such as one that edits in place. See [Choose a tool](https://obartra.github.io/proof-reducer/docs/choose/).

## Documentation

| If you want to | Read |
|---|---|
| Run it for the first time | [Quickstart](https://obartra.github.io/proof-reducer/docs/) |
| Look up a command or option | [CLI reference](https://obartra.github.io/proof-reducer/reference/) |
| Switch from lean-strip | [Coming from lean-strip](https://obartra.github.io/proof-reducer/docs/from-lean-strip/) |
| Set limits, keep more names or resume a run | [Configuration](https://obartra.github.io/proof-reducer/docs/configuration/) |
| Run it from a script or in CI | [Automation](https://obartra.github.io/proof-reducer/docs/automation/) |
| Fix an error | [Troubleshooting](https://obartra.github.io/proof-reducer/docs/troubleshooting/) |
| Learn how it finds unused code | [Method](docs/METHOD.md) |
| Learn exactly what is checked | [Gate policy](docs/GATE.md) |

## Contributing

Bug reports, results from your own projects and pull requests are all welcome. The [contributing guide](CONTRIBUTING.md) shows how to set up the code and run the tests in a few seconds, without installing Lean.

- [Report a bug](https://github.com/obartra/proof-reducer/issues/new?template=bug.yml)
- [Share a result](https://github.com/obartra/proof-reducer/issues/new?template=corpus.yml)

## Cite

Use [CITATION.cff](CITATION.cff), or **Cite this repository** on GitHub. Name the version you used.

## Acknowledgments

proof-reducer is built on [Lean](https://github.com/leanprover/lean4), and uses [Comparator](https://github.com/leanprover/comparator) for independent checks. [leaner](https://github.com/gmntl/leaner) and [`#show_unused`](https://leanprover-community.github.io/mathlib4_docs/Batteries/Tactic/ShowUnused.html) informed how it finds unused code.

Thanks to the authors of the projects measured here: [openai/math](https://github.com/openai/math), [zeta23](https://github.com/anthropics/formal-math), [LeanPool](https://github.com/LeanPool/lean-pool), [AxiomMath](https://github.com/AxiomMath/ramanujan-tau-misses-primes) and [Batteries](https://github.com/leanprover-community/batteries).

## License

[Apache 2.0](LICENSE). The projects measured here, and the ones you trim, keep their own licenses.

Created and maintained by [Oscar Bartra](https://github.com/obartra).
