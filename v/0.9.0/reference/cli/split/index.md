# split

Cuts the files that one module imports, so that a very large project becomes small enough to build. It takes seconds and builds nothing.

## Start here

```sh
proof-reducer split ./project --module Foo.Main
```

It prints how many files the module imports now and how many it would import after the change. [Read the full guide.](https://obartra.github.io/proof-reducer/v/0.9.0/docs/large-projects/)

## Common tasks

### Save the change as a patch

Apply it with `git apply`, then build the module as usual. Lean checks the proof when you build it.

```sh
proof-reducer split ./project --module Foo.Main \
  --patch ./split.patch
```

## Options

### project

The folder of your Lake project. Git URLs don’t work here.

Required

### --module

`NAME`

The module that holds the theorem you want.

Required

### --patch

`FILE`

Write the change to this new file as a Git patch. Without it, the command only shows what it would save.

### --name

`NAME`

Name for the new files that the patch adds. Change it if a file with that name already exists.

Default: Core

## See also

[What’s in the output](https://obartra.github.io/proof-reducer/v/0.9.0/reference/outputs/) · [Exit codes](https://obartra.github.io/proof-reducer/v/0.9.0/reference/exit-codes/) · [Supported Lean versions](https://obartra.github.io/proof-reducer/v/0.9.0/reference/compatibility/) · [Troubleshooting](https://obartra.github.io/proof-reducer/v/0.9.0/docs/troubleshooting/)
