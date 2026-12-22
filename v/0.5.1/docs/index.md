# Quickstart

Run `trim` on a local Lean project and build the result in `./trimmed`. The original checkout stays unchanged.

## What you’ll need

Use macOS or Linux, [Python 3.11+](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands), Git, curl and tar with zstd support. Compare your project’s `lean-toolchain` with the [supported versions](https://obartra.github.io/proof-reducer/v/0.5.1/reference/compatibility/).

Only build a project you trust. Lake hooks can execute code on your machine. Check the [memory and disk requirements](https://obartra.github.io/proof-reducer/v/0.5.1/verification/limits/) before starting.

## Install in a virtual environment

In the parent directory of your Lean project, install [v0.5.1](https://github.com/obartra/proof-reducer/releases/tag/v0.5.1). Choose a directory where `.venv` and `proof-reducer` don’t already exist. If installation succeeds, continue in the same shell.

```sh
python3 -m venv .venv &&
. .venv/bin/activate &&
git clone --branch v0.5.1 https://github.com/obartra/proof-reducer.git &&
cd proof-reducer &&
python3 -m pip install . &&
cd .. &&
proof-reducer --help
```

## Optional review

Replace `./project` with the path to the project and `Namespace.main` with the full theorem name. Choose an unused output directory.

```sh
proof-reducer report ./project --target Namespace.main --out ./review
```

Open `./review/report.md` for the file, line range and reason for each proposed deletion. The same data is in `./review/report.json`. Only the original project has been checked.

## Build the reduced project

You can run trim directly. Replace the path and target with your own. The second command builds the result again, so you’ll need Lake and the matching Lean toolchain in your shell.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed &&
(cd ./trimmed && lake build)
```

Keep `./trimmed.proof-reducer` on disk. Deleting it breaks the `./trimmed` symlink.

Before publishing, copy the reduced source and project configuration into a clean directory and build it there. Share that copy with the relevant records. The state directory can contain private inputs and caches.

[Recheck the result →](https://obartra.github.io/proof-reducer/v/0.5.1/verification/)

## Example with Batteries

This [example from the README](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands) uses a fixed revision of Batteries and the theorem `List.headD_eq_head?`. Check the source before running it.

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5 --target 'List.headD_eq_head?' --out ./batteries-trimmed
```

[Command reference →](https://obartra.github.io/proof-reducer/v/0.5.1/reference/)
