# Troubleshooting

Start with the message in your terminal. If it names a log file, open that file for the first error. A run that stops early may have no report.

## My project won’t build

If you see `build-modules failed, see` followed by a path, open that log. For a project you trust, run `lake build` in the original project with its own Lean version. Lake can run project code. Fix the first error there before trying again. If the original builds, compare the failing module and dependency versions in the log.

## Cannot find my theorem

`Cannot find Namespace.main in the project. Use its full name, including the namespace` means the name didn’t resolve. Replace the example with your theorem’s [full name](https://obartra.github.io/proof-reducer/latest/docs/#find-the-name-lean-uses). Check that the project path points to the right Lake package.

## My theorem uses sorry

If `forbidden axioms on` lists `sorryAx`, the proof depends on an unfinished proof. In Lean, run `#print axioms Namespace.main` with your theorem’s name. Check the lemmas it uses too. Complete the missing proof before retrying.

## The run seems stuck

A build or a proof check can take a long time. Look at the latest log for progress. A failed group of deletions can trigger several smaller builds. See [what happens during a run](https://obartra.github.io/proof-reducer/latest/docs/method/) and check your [time limits](https://obartra.github.io/proof-reducer/latest/docs/configuration/#time-memory-and-disk).

## Lean stopped for lack of memory

If the message says `GiB aggregate RSS exceeded` or `GiB aggregate memory footprint exceeded`, fewer simultaneous jobs can help. Resume with `--jobs 1`. If the original project is too large to build, try [split](https://obartra.github.io/proof-reducer/latest/docs/large-projects/).

## A download failed

For `git-clone failed, see`, check the URL and your access to the repository. For `download-toolchain failed, see`, check the network error in the log before retrying. If you see `Lean archive SHA-256 mismatch`, don’t use the archive. Check the download source and retry with a fresh output path.

## The final checks rejected the result

`Final result has no passing mandatory kernel gate` means the tool couldn’t confirm the result. Don’t share it as checked. Read `error` in the run’s `report.json` and the last failed log. Keep the original project and report the failure with the target name and Lean version. Remove private details first.

## Resume an interrupted run

Keep the folder beside the output. It holds `checkpoint.json`, which records where to continue. If you see `--resume requires the original checkpoint`, restore that folder or start again with a fresh output path. For the Quickstart example with your own project, use the same version and repeat the original command with `--resume`, even if the output link hasn’t appeared.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --resume
```

## Output already exists

If you see `--out must not exist` or `run state exists`, resume the previous run or choose an unused `--out` path. For patches, choose a fresh patch path too.

## Missing compiled targets

`report --fast requires a locally compiled project` means you need to run `lake build` first in a trusted checkout. For Git URLs, omit `--fast`.

## Not enough disk space

For `insufficient free working space at`, free space on the drive named in the message. Check the cache drive too. Other programs can use up space during a run. For `run workspace allocation cap reached`, check [your disk limits](https://obartra.github.io/proof-reducer/latest/docs/configuration/#time-memory-and-disk).

## Unsupported Lean toolchain

Compare `lean-toolchain` with the [supported Lean versions](https://obartra.github.io/proof-reducer/latest/reference/compatibility/). A release candidate and a final release are different. If you upgrade Lean, rebuild and check the original project with that version first.

## Nothing was removed

Check the report for names you protected, changes the tool had to undo and time limits. Some unused code may remain even if the tool found no safe changes.

## Imports missing from a patched dependency

A project can patch its dependencies in a hook that runs only with `lake update`. A fresh copy then misses those changes, and the original project fails to build with errors such as unknown module prefix or bad import. Add `--lake-update` to a new run.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --lake-update
```

Locked revisions and project files must stay the same. The final checks require identical dependency changes.
