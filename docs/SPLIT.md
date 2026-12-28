# Splitting before the first build

Some proofs are too large to build only because they import files that they barely use. `proof-reducer split` makes a patch that cuts those imports. It reads source text, so it takes seconds and doesn't build anything.

```sh
proof-reducer split ./project --module Foo.Main
proof-reducer split ./project --module Foo.Main --patch ./split.patch
```

The first command shows how many files the module imports before and after. The second also writes a patch. Apply it from the root of the Git repository, then build the module:

```sh
git apply ./split.patch
lake build Foo.Main
```

`--module` is the module that holds the theorem you want. Once it builds, you can run `trim` to remove the unused code that remains.

## What it changes

The command looks for connector files. These hold only theorems that link other results, open no namespaces and write every project name in full. Importing one pulls in whatever any of its theorems needs.

For each connector, the command:

- moves the theorems that your module reaches into a new file, `<connector>/Core.lean`
- gives the new file only the imports that those theorems need
- makes the original file import the new one, so other modules keep access to every theorem

Use `--name` if a `Core` file already exists. Your checkout stays unchanged until you apply the patch.

## Results

Both examples are from [openai/math](https://github.com/openai/math) at commit `25d68c071b4859f800ddbe07a3d51f37830104d2`.

| Module | Project files imported | Lines |
|---|---:|---:|
| `OAI.NumberTheory.Transcendence.Exponential.FourExponentials` | 4,808 → 690 | 1,162,162 → 196,818 |
| `OAI.NumberTheory.Transcendence.Schanuel` | 5,985 → 1,886 | 1,409,585 → 464,049 |

The smaller four exponentials version built in 23 minutes on a 2-core machine with 8 GB of memory. The largest process used 2.9 GiB. Its statements matched the published ones, and it used only the standard axioms.

`trim` then took four exponentials down further. Counting lines of code without blank lines or comments, the project went from 885,399 lines to 148,398 with `split` and to 127,507 with `trim`. The result passed every [check](GATE.md). The `trim` run took 3 hours and 20 minutes and used 20.6 GiB of memory, with v0.8.1.

Most projects have no connector files, and for those the command changes nothing. Out of 226 larger proofs in openai/math, an early version cut more than 20% of the files in 5. All 5 were closely related.

## Limits

- **The patch is a proposal.** The command doesn't run Lean. Build the module, then compare its statement and axioms with the original.
- **It can miss names.** It reports any project name that it couldn't find. You may need to add an import by hand.
- **It doesn't check ordinary files for unused imports.** In Schanuel, moving five definitions out of one more file by hand brings the total down to 1,711 files.
- **A smaller project may still need a lot of memory.** One large file that your proof uses will stay.
