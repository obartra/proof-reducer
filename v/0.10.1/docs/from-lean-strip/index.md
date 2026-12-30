# Coming from lean-strip

If your project works with lean-strip, `trim` can use the same Comparator file.

## Run it

Run this in the folder with your Lake project. It keeps every result in the project’s Comparator file, and writes the smaller project to a new folder next to yours.

```sh
proof-reducer trim
```

If the project has several Comparator files, choose one with `--comparator`.

## What’s different

Your project stays as it is.  lean-strip edits it in place and keeps a backup. `trim` writes a separate project. To change your own, [get patches](https://obartra.github.io/proof-reducer/v/0.10.1/docs/patches/) and add `--profile extract` to remove as much as possible.

It checks more.  Both check that the result proves the same statements. `trim` also has Lean check the original’s own proofs again, so it can take longer. Use `--quick` to skip that part.

The Lean versions differ.  Compare your `lean-toolchain` file with the [supported versions](https://obartra.github.io/proof-reducer/v/0.10.1/reference/compatibility/).

## Options

| lean-strip | trim |
| --- | --- |
| `lean-strip` | `proof-reducer trim` |
| `--comparator FILE` | The same |
| `--quiet` | The same |
| `--jobs N` | The same. The default is one for each core with 4 GiB of memory. |
| `--dry-run` | Not needed. `trim` never changes your project. For a list of what looks unused, use [report](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/). |
| `--force` | Not needed. `trim` works on a copy, so uncommitted changes are safe. Only [patches](https://obartra.github.io/proof-reducer/v/0.10.1/docs/patches/) need a clean commit. |
| `--clean-certify` | Not needed. `trim` always builds the whole result. |
| `--keep-work` | Not needed. The records stay in the `.proof-reducer` folder next to the result. |
| `--timeout SECONDS` | `--max-seconds`, but it limits the whole run, not each command. |
| `--memory SIZE` | `--memory-gib N`. The run stops if it needs more. It doesn’t need a container. |
| `--container` | No equivalent. Only use projects you trust, or set up an isolated machine first. |
| `--skip-comparator` | No equivalent. Lean always checks the result. `--quick` skips checking the original’s own proofs. |
| `--graph-only`, `--retain-lean-only` | No equivalent. |

[All the options of trim](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/) · [Which tool to choose](https://obartra.github.io/proof-reducer/v/0.10.1/docs/choose/)
