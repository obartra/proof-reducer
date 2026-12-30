# report

Lists what looks unused, with the file and line of each item. It removes nothing.

## Start here

```sh
proof-reducer report ./project --target Namespace.main --out ./review
```

Open `report.md` in the new folder. These are suggestions. Only `trim` checks that the theorems still hold without them.

## Common tasks

### Get a quick list

If you’ve already run `lake build`, skip the build and the checks.

```sh
proof-reducer report ./project --target Namespace.main --out ./review \
  --fast
```

### See what patches would remove

`cleanup` is the setting that patches use.

```sh
proof-reducer report ./project --target Namespace.main --out ./review \
  --profile cleanup
```

### Look at private names only

```sh
proof-reducer report ./project --target Namespace.main --out ./review \
  --only internal
```

### Keep other names too

List them in a text file, one per line.

```sh
proof-reducer report ./project --target Namespace.main --out ./review \
  --keep ./keep.txt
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

Can’t be used with [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#slow) or [--aggressive](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#aggressive)

## What to remove

### --profile

`extract | cleanup`

Which names to consider. `extract` looks for unused declarations across the project. `cleanup` focuses on groups of numbered names.

Default: extract

### --include

`NAME`

With `cleanup`, also consider this declaration or module. Repeat it to add more.

Needs [--profile](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#profile)

## Output

### --out

`FOLDER`

A new folder for the result. It must not exist yet.

Default: <project>-report next to the project

### --resume

Continue a run that stopped. Repeat the original command and add this option.

### --quiet

Hide progress on stderr. Errors still appear.

## Speed and limits

### --fast

Skip the build and read the files that your last `lake build` left. This takes seconds or minutes, but the list may be out of date if you changed the code since.

Can’t be used with [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#slow) or [--baseline-from](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#baseline-from) or [--lake-update](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#lake-update)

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

Can’t be used with [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#slow) or [--fast](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#fast)

### --cache-dir

`FOLDER`

Folder for downloads and saved analysis. Share it between runs to save time.

Default: .proof-reducer-cache next to the output folder

### --toolchain-dir

`FOLDER`

Use the Lean compiler in this folder. It has to match the version your project asks for.

Default: an installed compiler, or a download

## Rarely needed

### Show 13 options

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

Can’t be used with [--fast](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#fast)

### --stream-threshold

`N`

Projects with more modules than this are analyzed in parts to save memory.

Default: 64

### --timings

Record how much time and memory each step takes.

### --merged

The standard method. You don’t need to set it for trim.

Can’t be used with [--slow](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#slow)

### --slow

Use the first version of the removal method. It takes longer.

Can’t be used with [--merged](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#merged) or [--only](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#only) or [--fast](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#fast) or [--lake-update](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#lake-update)

### --root-analysis

Read only your project’s own compiled files. This is already the default with `--fast`.

Needs [--fast](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#fast) · Can’t be used with [--no-root-analysis](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#no-root-analysis) or [--analysis-batch-commit](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#analysis-batch-commit)

### --no-root-analysis

Use the earlier analysis with `--fast`.

Can’t be used with [--root-analysis](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#root-analysis)

### --aggressive

With `--fast`, also suggest unused public lemmas and instances that carry attributes. Nothing checks these suggestions.

Needs [--fast](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#fast) · Can’t be used with [--only](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#only) · Experimental

### --analysis-batch-commit

With `--fast`, save the analysis in batches.

Needs [--fast](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#fast) · Can’t be used with [--root-analysis](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/report/#root-analysis) · Experimental

## See also

[What’s in the output](https://obartra.github.io/proof-reducer/v/0.10.1/reference/outputs/) · [Exit codes](https://obartra.github.io/proof-reducer/v/0.10.1/reference/exit-codes/) · [Supported Lean versions](https://obartra.github.io/proof-reducer/v/0.10.1/reference/compatibility/) · [Troubleshooting](https://obartra.github.io/proof-reducer/v/0.10.1/docs/troubleshooting/)
