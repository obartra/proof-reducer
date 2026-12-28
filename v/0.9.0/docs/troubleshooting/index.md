# Troubleshooting

Check stderr first. A failure before initialization may leave no report.

## Resume an interrupted run

Keep the sibling state directory and checkpoint.json. Use the original command and version with the same arguments and output path, even if the symlink is missing.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --resume
```

## Output already exists

If you are starting a different run, choose a new --out and a fresh patch path. Do not overwrite the original evidence.

## Missing compiled targets

Run lake build on a trusted local checkout before report --fast. For Git URLs, use a full report.

## Disk or memory limit

If the original project is too large to build, try [split](https://obartra.github.io/proof-reducer/v/0.9.0/docs/large-projects/) first. Check free space on both volumes. Other writers count toward the free-space budget. If a run needs too much memory, use a lower `--jobs`. [Review budgets.](https://obartra.github.io/proof-reducer/v/0.9.0/docs/configuration/)

## Unsupported Lean version

Compare lean-toolchain with the [supported pins](https://obartra.github.io/proof-reducer/v/0.9.0/reference/compatibility/). Changing the pin changes the input you are checking.

## No removals

Inspect the time budget, protected declarations and restored edits. An empty diff does not establish minimality.

## Imports missing from a patched dependency

A project can patch its dependencies in a hook that runs only with `lake update`. A fresh copy then misses those changes, and the baseline fails with errors such as unknown module prefix or bad import. Add `--lake-update` to a new run.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --lake-update
```

Locked revisions and project files must stay the same. The final checks require identical dependency changes.
