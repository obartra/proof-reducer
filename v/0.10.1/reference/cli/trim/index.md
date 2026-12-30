# trim

Tries to remove code your theorems don’t use and has Lean check the result. Your own project never changes.

## Start here

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

kernel tier passed  means Lean rechecked the proofs and the tool confirmed that the target statements match. Open `./trimmed` to see the Lake project. Deleting `./trimmed.proof-reducer` breaks that link.

## Common tasks

### Use a Comparator file

If your project has only one, run `proof-reducer trim` in the project folder with no options. If it has several, choose one.

```sh
proof-reducer trim \
  --comparator ./entries/A/comparator.json
```

### Get a result sooner

Lean checks the result, but not the proofs in the original project.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --quick
```

### Keep several theorems

Repeat `--target`.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --target Namespace.other
```

### Keep other names too

List them in a text file, one per line.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --keep ./keep.txt
```

### Get patches for your own project

Use this to clean up a project that you maintain. By default, patches focus on groups of numbered names. Add `--profile extract` to consider other unused declarations too.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --emit-patches ./patches
```

### Leave public names alone

Remove only private declarations.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --only internal
```

### Remove unneeded imports as well

This adds a rebuild.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --trim-imports
```

### Continue a run that stopped

Repeat the same command and add `--resume`.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --resume
```

### Leave room for other work

Limit the cores and memory it uses.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed \
  --jobs 2 --memory-gib 8
```

## What to keep

### project

The folder of your Lake project, or a Git URL followed by @ and a commit hash.

Default: the current folder

### --target

`NAME`

The full name of a theorem or definition to keep. Repeat it to keep more than one. Without it, the project’s Comparator file says what to keep.

### --comparator

`FILE`

A Comparator file. Every result that it lists is kept. You need this only if the project has more than one.

### --keep

`FILE`

A text file of other names to keep, one full name per line. Everything they depend on stays too.

### --only

`internal`

Remove only private declarations. Public names and all files stay.

Can’t be used with [--quick](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#quick) or [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#slow) or [--trim-imports](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#trim-imports)

## What to remove

### --profile

`extract | cleanup`

Which names to consider. `extract` looks for unused declarations across the project. `cleanup` focuses on groups of numbered names.

Default: extract, or cleanup with --emit-patches

### --include

`NAME`

With `cleanup`, also consider this declaration or module. Repeat it to add more.

Needs [--profile](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#profile)

### --trim-imports

Also remove imports that another import already provides. This adds a rebuild.

Can’t be used with [--quick](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#quick) or [--only](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#only) or [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#slow)

## Output

### --out

`FOLDER`

A new folder for the result. It must not exist yet.

Default: <project>-trimmed next to the project

### --emit-patches

`FOLDER`

Write Git patches to this folder, against your original project. Commit your changes first. Lean checks the complete series. Check any subset separately.

Can’t be used with [--quick](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#quick)

### --resume

Continue a run that stopped. Repeat the original command and add this option.

### --quiet

Hide progress on stderr. Errors still appear.

## Speed and limits

### --quick

Check the reduced proofs and their axioms against the allowed list. The statements must still match. The original’s own proofs aren’t checked.

Can’t be used with [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#slow) or [--only](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#only) or [--trim-imports](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#trim-imports) or [--emit-patches](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#emit-patches)

### --jobs

`N`

How many jobs to run at once. Use fewer to leave room for other work or to save memory.

Default: one for each core with 4 GiB of memory

### --memory-gib

`N`

How much memory the run may use, in GiB. The run stops if it needs more.

Default: 80% of the machine’s memory

### --min-free-gib

`N`

How much disk space to leave free, in GiB. The run stops before it uses more.

Default: 5

### --max-seconds

`N`

Time limit for the whole run, in seconds. If time runs short, some unused code may stay in the result.

Default: 43,200 (12 hours)

### --baseline-seconds

`N`

Time limit for building and checking the original project, in seconds. Raise it with `--max-seconds` for a large project. A stopped run can resume with a higher value.

Default: 21,600 (6 hours)

## Project setup

### --subdir

`FOLDER`

Folder of the Lean package, if it isn’t at the top of the repository.

### --lake-update

Run `lake update` in the copy before building. Use it if the project changes its dependencies during `lake update`.

Can’t be used with [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#slow)

### --cache-dir

`FOLDER`

Folder for downloads and saved analysis. Share it between runs to save time.

Default: .proof-reducer-cache next to the output folder

### --toolchain-dir

`FOLDER`

Use the Lean compiler in this folder. It has to match the version your project asks for.

Default: an installed compiler, or a download

## Rarely needed

### Show 10 options

### --recheck-dependencies

Check every imported module again, for the original and for the result, without using saved records. This only matters on Lean 4.34 and earlier.

### --max-run-bytes

`N`

Stop if free disk space drops by more than this many bytes. Files written by other programs count too.

Default: 100,000,000,000 (100 GB)

### --build-growth-bytes

`N`

How much disk space you expect the build to add, in bytes. The run won’t start without that much room.

Default: 4,000,000,000 (4 GB)

### --erase-finished-scratch

Delete temporary build files when the run finishes. Your result and its records stay.

### --baseline-from

`FOLDER`

Reuse the checked original from an earlier run. The project, commit, compiler and targets must be the same.

### --stream-threshold

`N`

Projects with more modules than this are analyzed in parts to save memory.

Default: 64

### --timings

Record how much time and memory each step takes.

### --merged

The standard method. You don’t need to set it for trim.

Can’t be used with [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#slow)

### --slow

Use the first version of the removal method. It takes longer.

Can’t be used with [--quick](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#quick) or [--merged](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#merged) or [--only](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#only) or [--lake-update](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#lake-update) or [--trim-imports](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#trim-imports)

### --no-root-analysis

Use the earlier analysis with `--fast`.

## See also

[What’s in the output](https://obartra.github.io/proof-reducer/v/0.10.1/reference/outputs/) · [Exit codes](https://obartra.github.io/proof-reducer/v/0.10.1/reference/exit-codes/) · [Supported Lean versions](https://obartra.github.io/proof-reducer/v/0.10.1/reference/compatibility/) · [Troubleshooting](https://obartra.github.io/proof-reducer/v/0.10.1/docs/troubleshooting/)
