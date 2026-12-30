# Configuration

Pass options on the command line. If you need to preserve additional declarations, list them in a text file and give its path to `--keep`.

## Redundant imports

Add `--trim-imports` to remove imports that another import already provides. The whole project is checked afterwards. See the [option](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/trim/#trim-imports).

## Multiple theorems

Repeat `--target` for each theorem. If the Lean package is in a subdirectory, pass its path with `--subdir`. For a Git URL, append `@` and the commit hash in hexadecimal.

```sh
proof-reducer trim ./project --target Namespace.main --target Namespace.other --out ./both
```

Replace both example names with declarations in your project.

## The keep file

Write one fully qualified declaration name per line. Blank lines and comments beginning with `#` are allowed. The tool keeps each declaration and its compiled dependencies. An unknown name stops the run.

```text
# Replace these examples with existing names
Namespace.publicLemma
Namespace.publicDef
```

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --keep ./keep.txt
```

## Time, memory and disk

The time limit is [12 hours](https://github.com/obartra/proof-reducer/blob/4908b6c632cc09eaf96c2d2f77b0855cc77b60e6/stage1/v01.py) unless you change it. The number of jobs and the memory limit depend on your machine.

Lower `--jobs` to run fewer tasks at once. Set `--memory-gib` to limit how much memory the run may use.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --jobs 2 --memory-gib 8
```

To save time across runs, give each one the same `--cache-dir`. See [all the limits](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/trim/#speed-and-limits) and their defaults.

## Interrupted runs

Keep `<out>.proof-reducer`. Its `checkpoint.json` file tells the tool where to continue. Repeat the original command with `--resume` and the same `--out` path, even if the output symlink doesn’t exist yet. For the keep-file example, run

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --keep ./keep.txt --resume
```

If you’ve changed the source, options or saved files, the checkpoint may no longer match. Start a new run in a different output directory.

[Resource limits →](https://obartra.github.io/proof-reducer/v/0.10.0/verification/limits/)
