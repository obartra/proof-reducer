# Protect public names

Use a keep file for named entry points, or limit changes to private commands.

## Run

Put one fully qualified name per line in `keep.txt`. Blank lines and # comments are allowed. Unknown names stop the run.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --keep ./keep.txt
```

## Check the result

The listed names and their compiled dependencies are protected. For a wider restriction, replace the keep option with `--only internal`. This preserves public commands and the module layout.

## Next step

[Review what the checks cover](https://obartra.github.io/proof-reducer/v/0.10.1/verification/limits/) and build dependent packages separately.
