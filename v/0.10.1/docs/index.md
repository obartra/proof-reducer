# Quickstart

Try `trim` on a theorem from Batteries. Then use it on your own project without changing your checkout.

## What you’ll need

Use macOS or Linux, [Python 3.11+](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install), Git, curl and tar with zstd support. Compare your project’s `lean-toolchain` with the [supported versions](https://obartra.github.io/proof-reducer/v/0.10.1/reference/compatibility/).

Only build a project you trust. Lake hooks can execute code on your machine. Check the [memory and disk requirements](https://obartra.github.io/proof-reducer/v/0.10.1/verification/limits/) before starting.

## Install

With [uv](https://docs.astral.sh/uv/getting-started/installation/), one command installs [v0.10.1](https://github.com/obartra/proof-reducer/releases/tag/v0.10.1). If you don’t have a suitable Python, uv downloads one.

```sh
uv tool install git+https://github.com/obartra/proof-reducer@v0.10.1 &&
proof-reducer --help
```

### Without uv

Choose a directory where `.venv` and `proof-reducer` don’t already exist. If installation succeeds, continue in the same shell.

```sh
python3 -m venv .venv &&
. .venv/bin/activate &&
git clone --depth 1 --branch v0.10.1 https://github.com/obartra/proof-reducer.git &&
python3 -m pip install ./proof-reducer &&
proof-reducer --help
```

## Try it on Batteries

You don’t need a local project. Review the [Batteries source](https://github.com/leanprover-community/batteries/tree/66e469188fe07963e5cf666c7d4433f45b8131c5) first. Run this in the same shell with an unused output path.

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5 \
  --target Nat.bisect_true --out ./batteries-trimmed
```

This keeps `Nat.bisect_true`, which says that a bisection search ends at a number that passes the test. It took about a minute on a 2-core machine, after downloading the compiler. At the end you’ll see:

```text
kernel tier passed: /home/you/batteries-trimmed
Report: /home/you/batteries-trimmed.proof-reducer/report.md
```

The original has 270 files and 20,548 lines of code. The result has 3 files and 78 lines.

`kernel tier passed` means Lean’s kernel rechecked the proof. The tool also checked that `Nat.bisect_true` still has exactly the same statement and uses only allowed axioms.

Open `./batteries-trimmed` to see the smaller project. It’s a link into `./batteries-trimmed.proof-reducer`. That folder holds the project and the run’s report, `report.md`. Deleting it breaks the link.

## Find the name Lean uses

Look for the theorem in its source file. If you see `theorem main` inside `namespace Namespace`, the full name is `Namespace.main`. After the namespace ends, try `#check Namespace.main` in your Lean editor. If Lean shows the expected statement, use that name.

Repeat `--target` for every result you need. [Which results should I keep?](https://obartra.github.io/proof-reducer/v/0.10.1/docs/extract/#targets)

## Trim your project

Replace `./project` with your Lake project directory and `Namespace.main` with the full name. Choose a fresh output path.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

Open `./trimmed` and keep `./trimmed.proof-reducer` beside it. Before sharing, copy the source and project configuration into a clean directory and build there. The folder with the report can contain private inputs and caches.

See also [report](https://obartra.github.io/proof-reducer/v/0.10.1/docs/review/) for a list of possible deletions. You can skip that step.

[Recheck the result →](https://obartra.github.io/proof-reducer/v/0.10.1/verification/)
