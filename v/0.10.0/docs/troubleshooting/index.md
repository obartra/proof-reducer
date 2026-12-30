# Troubleshooting

Every error says what went wrong and what to do next. Search this page for the first line of yours.

## Ask a coding agent to fix it

Most errors end with a short prompt. Copy the whole message, from `proof-reducer:` to the end, and paste it into a coding agent. It works in a web chat too, because the message includes the error and your command.

The prompt tells the agent not to change your theorems or use `sorry`, and to show you any bug report before you post it. The message contains your paths, so read it before you share it.

## Your project doesn’t build, so nothing was trimmed

The message shows Lean’s first error. Run `lake build` in the original project and fix it there. If the project builds on its own, compare its Lean version and dependencies with the ones in the log.

## Cannot find my theorem

`Cannot find Namespace.main in the project.` Use the [full name](https://obartra.github.io/proof-reducer/v/0.10.0/docs/#find-the-name-lean-uses). If a similar name exists, the message suggests it. Check that the project path points to the right Lake package.

## A requested proof depends on sorry

A proof that your theorem uses is unfinished. In Lean, run `#print axioms Namespace.main` with your theorem’s name. Check the lemmas it uses too. Complete the missing proof, then start a new run.

## The run seems stuck

The run prints each step as it starts. A build or a proof check can take a long time, and after a minute without news it prints `Still working`. Use `--quiet` to hide these lines. A failed group of deletions can trigger several smaller builds. See [what happens during a run](https://obartra.github.io/proof-reducer/v/0.10.0/docs/method/) and your [time limits](https://obartra.github.io/proof-reducer/v/0.10.0/docs/configuration/#time-memory-and-disk).

## The run ran out of memory

Use a smaller `--jobs`, or a larger `--memory-gib` if the machine has more to give. If you see `The system stopped the build`, other programs may have needed the memory. If the original project is too large to build, try [split](https://obartra.github.io/proof-reducer/v/0.10.0/docs/large-projects/).

## There isn’t enough time left

The tool stops early if the final checks wouldn’t fit in the time limit. Start again with a larger `--max-seconds`. If the message names `--baseline-seconds`, raise that too.

## A download failed

Check your connection, the address and your access to the repository. If you see `Lean archive SHA-256 mismatch`, don’t use the archive. Check the download source and start a new run.

## The trimmed project failed a final check

Your project is unchanged and no result was published. This is usually a problem in proof-reducer. [Report it](https://github.com/obartra/proof-reducer/issues) with the target name, the Lean version and the failed check. Remove private details first.

## This looks like a bug in proof-reducer

Please [report it](https://github.com/obartra/proof-reducer/issues). The log has the details. Check it for private paths before you share it.

## Resume an interrupted run

Repeat the same command with `--resume`. Keep the folder beside the output, because it records where to continue. If the project changed since then, start a new run. The message gives you the command.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --resume
```

## This output path already has files

Use the command in the message. It continues the previous run if that’s possible, or starts a new one in an unused folder. For patches, choose a fresh patch path too.

## The compiled project is unavailable

`report --fast` reads a finished build. Run `lake build` in the project first, or omit `--fast`.

## The run needs more available disk space

The message shows how much is free. Check the drive with the output and the one with the cache. Other programs can use up space during a run. If you see `The run reached its disk usage limit`, raise `--max-run-bytes`.

## Lean isn’t supported

Compare `lean-toolchain` with the [supported Lean versions](https://obartra.github.io/proof-reducer/v/0.10.0/reference/compatibility/). The message names the closest one. A release candidate and a final release are different. If you upgrade Lean, build the original project with that version first.

## Nothing was removed

Check the report for names you protected, changes the tool had to undo and time limits. Some unused code may remain even if the tool found no safe changes.

## Imports missing from a patched dependency

A project can patch its dependencies in a hook that runs only with `lake update`. A fresh copy then misses those changes, and the original project fails to build with errors such as unknown module prefix or bad import. Add `--lake-update` to a new run.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --lake-update
```

Locked revisions and project files must stay the same. The final checks require identical dependency changes.
