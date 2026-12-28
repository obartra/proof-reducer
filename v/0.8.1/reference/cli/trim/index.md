# trim

Build a reduced project or a checked patch series. The source checkout stays unchanged.

## Usage

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

Use a fresh output path. [Locate the output](https://obartra.github.io/proof-reducer/v/0.8.1/reference/outputs/) · [Interpret exit codes](https://obartra.github.io/proof-reducer/v/0.8.1/reference/exit-codes/) · [Supported toolchains](https://obartra.github.io/proof-reducer/v/0.8.1/reference/compatibility/)

## project

Required · string

Local Lake checkout or Git URL with @ and a hexadecimal revision.

```sh
proof-reducer trim ./project --target Namespace.main --out ./result
```

## --target

Required · string · repeatable

Fully qualified declaration to preserve. Repeat for multiple targets.

```sh
proof-reducer trim ./project --target Namespace.main --out ./result
```

## --out

Required · path

Fresh destination. For report the default is a sibling named -report, or ./proof-reducer-report for Git inputs.

```sh
proof-reducer trim ./project --target Namespace.main --out ./result
```

## --resume

Optional · boolean

Continue the same run with the same inputs, options and checkpoint.

Default

off

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --resume
```

## --profile

Optional · extract | cleanup

Choose cleanup for numbered families or extract for all eligible declarations. Patches default to cleanup. Other outputs default to extract.

Default

cleanup for patches, extract otherwise

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --profile cleanup
```

## --include

Optional · string · repeatable

Opt a declaration or module into cleanup by exact name. Keep rules and reference protections still apply.

Default

none

Requires

[--profile](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#profile)

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --profile cleanup --include Namespace.extra
```

## --timings

Optional · boolean

Record CPU and sampled memory use by phase.

Default

off

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --timings
```

## --no-root-analysis

Optional · boolean

Disable the root collector for fast reports.

Default

off

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --no-root-analysis
```

## --jobs

Optional · integer

Maximum parallel jobs. Derived from CPU count and memory, capped at four by default.

Default

machine-dependent

Range

1 to unbounded

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --jobs 2
```

## --memory-gib

Optional · integer

Memory budget in GiB. Defaults to 65% of physical memory rounded down, bounded to 1–36.

Default

machine-dependent

Range

1 to 36

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --memory-gib 2
```

## --max-seconds

Optional · integer

Total wall time budget in seconds. Short runs can withdraw untested proposals.

Default

43,200

Range

1 to unbounded

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --max-seconds 43200
```

## --baseline-seconds

Optional · integer

Cumulative baseline budget in seconds. Raise it with --max-seconds for a large project. A stopped run can resume with a higher value.

Default

21,600

Range

1 to unbounded

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --baseline-seconds 21600
```

## --build-growth-bytes

Optional · integer

Estimated additional space for the build, in bytes.

Default

4,000,000,000

Range

1 to unbounded

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --build-growth-bytes 4000000000
```

## --max-run-bytes

Optional · integer

Limit the observed loss of free space on the volume, including concurrent writers.

Default

100,000,000,000

Range

1 to unbounded

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --max-run-bytes 100000000000
```

## --cache-dir

Optional · path

Shared download and analysis cache. Defaults to .proof-reducer-cache beside the output.

Default

unset

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --cache-dir ./cache
```

## --erase-finished-scratch

Optional · boolean

Allow cleanup of unpublished scratch payload after completion. Keep source, records and caches.

Default

off

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --erase-finished-scratch
```

## --subdir

Optional · string

Path to the Lean package within the repository.

Default

package root

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --subdir lean
```

## --toolchain-dir

Optional · path

Directory for compiler installations.

Default

unset

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --toolchain-dir ./toolchains
```

## --keep

Optional · path · since v0.2.0

UTF-8 file of fully qualified names, one per line. Protects their compiled dependencies too.

Default

unset

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --keep ./keep.txt
```

## --only

Optional · internal

Restrict removal to private commands. Preserve the module layout and public declarations.

Default

unset

Conflicts

[--slow](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#slow), [--trim-imports](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#trim-imports)

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --only internal
```

## --merged

Optional · boolean · since v0.3.0

Combine compiled and source references in one plan. The default for trim.

Default

on

Conflicts

[--slow](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#slow)

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --merged
```

## --slow

Optional · boolean

Use the earlier sweep and source-reference passes.

Default

off

Conflicts

[--merged](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#merged), [--only](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#only), [--lake-update](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#lake-update), [--trim-imports](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#trim-imports)

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --slow
```

## --baseline-from

Optional · path

Reuse a matching, retained kernel-checked baseline directory. Input, manifest, compiler and targets must agree.

Default

unset

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --baseline-from ./previous.proof-reducer/passes/baseline-01
```

## --lake-update

Optional · boolean

Run lake update in the private copy before building. Use it when the project’s update hook patches its dependencies. Locked revisions and project files must stay the same.

Default

off

Conflicts

[--slow](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#slow)

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --lake-update
```

## --stream-threshold

Optional · integer

Root-package module count above which analysis streams the dependency cone.

Default

64

Range

0 to unbounded

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --stream-threshold 64
```

## --trim-imports

Optional · boolean · since v0.5.1

Remove redundant ordinary imports after declaration selection. Recheck import order and run the kernel checks.

Default

off

Conflicts

[--only](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#only), [--slow](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#slow)

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --trim-imports
```

## --emit-patches

Optional · path · since v0.2.0

Write patches for a clean Git checkout. The complete applied series is checked. Individual subsets carry no such guarantee.

Default

unset

```sh
proof-reducer trim ./project --target Namespace.main --out ./result --emit-patches ./patches
```
