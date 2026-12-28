# CLI reference

The supported integration surface is the command line and its output files. Python implementation modules are internal.

## Commands

[trim](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/) builds and checks a reduced project or a full patch series.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

[report](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/report/) proposes deletions for inspection. No proposal has passed a deletion check.

```sh
proof-reducer report ./project --target Namespace.main --out ./review
```

[split](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/split/) cuts the files a module imports before the first build. The patch is unchecked until you build it.

```sh
proof-reducer split ./project --module Foo.Main
```

## Common options

[--target](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#target) · [--keep](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#keep) · [--only](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#only) · [--resume](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#resume) · [--jobs](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#jobs) · [--memory-gib](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#memory-gib) · [--emit-patches](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#emit-patches) · [--trim-imports](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/trim/#trim-imports) · [--fast](https://obartra.github.io/proof-reducer/v/0.8.1/reference/cli/report/#fast)

## Automation

[Files and directories](https://obartra.github.io/proof-reducer/v/0.8.1/reference/outputs/) · [report.json](https://obartra.github.io/proof-reducer/v/0.8.1/reference/outputs/report-json/) · [Exit codes](https://obartra.github.io/proof-reducer/v/0.8.1/reference/exit-codes/) · [Machine-readable docs](https://obartra.github.io/proof-reducer/v/0.8.1/reference/machine/) · [CI and agents](https://obartra.github.io/proof-reducer/v/0.8.1/docs/automation/)
