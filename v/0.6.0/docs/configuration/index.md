# Configuration

Pass options on the command line. If you need to preserve additional declarations, list them in a text file and give its path to `--keep`.

## Redundant imports

Add `--trim-imports` to the default trim command to check redundant direct imports. The full project is checked after deletion. See the [command and restrictions](https://obartra.github.io/proof-reducer/v/0.6.0/reference/cli/trim/#trim-imports).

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

The default time limit is [12 hours](https://github.com/obartra/proof-reducer/blob/e405ccf80cd9a91a33854318e5fde1083c1a2776/README.md#install-and-commands). The worker count and memory budget depend on your machine. The hard memory limit is [36 GiB RSS](https://github.com/obartra/proof-reducer/blob/e405ccf80cd9a91a33854318e5fde1083c1a2776/README.md#status-and-limits).

--jobs

Limit concurrent workers.

--memory-gib

Set the memory budget in GiB.

--max-seconds

Bound the run time in seconds.

--cache-dir

Share a stable cache directory across runs.

--max-run-bytes

Limit the drop in free disk space, including writes by other processes.

[Storage and shutdown rules ↗](https://github.com/obartra/proof-reducer/blob/e405ccf80cd9a91a33854318e5fde1083c1a2776/docs/METHOD.md#bounded-disk-use)

## Interrupted runs

Keep the entire `<out>.proof-reducer` directory, including `checkpoint.json`. Repeat the original command with `--resume` and the same `--out` path, even if the output symlink doesn’t exist yet. For the keep-file example, run

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --keep ./keep.txt --resume
```

If you’ve changed the source, options or saved files, the checkpoint may no longer match. Start a new run in a different output directory.

[Resource limits →](https://obartra.github.io/proof-reducer/v/0.6.0/verification/limits/)
