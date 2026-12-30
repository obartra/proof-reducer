# CLI reference

There are three commands. None of them changes your project.

## Which command?

[Get a smaller project that keeps your theorems `trim`→](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/trim/)[See what looks unused before removing anything `report`→](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/report/)[Make a very large project small enough to build `split`→](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/split/)

## trim

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

[Common tasks and options](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/trim/)

## report

```sh
proof-reducer report ./project --target Namespace.main --out ./review
```

[Common tasks and options](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/report/)

## split

```sh
proof-reducer split ./project --module Foo.Main
```

[Common tasks and options](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/split/)

## For scripts and CI

[Exit codes](https://obartra.github.io/proof-reducer/v/0.10.0/reference/exit-codes/) · [Files and directories](https://obartra.github.io/proof-reducer/v/0.10.0/reference/outputs/) · [report.json](https://obartra.github.io/proof-reducer/v/0.10.0/reference/outputs/report-json/) · [Machine-readable docs](https://obartra.github.io/proof-reducer/v/0.10.0/reference/machine/) · [CI and automation](https://obartra.github.io/proof-reducer/v/0.10.0/docs/automation/)
