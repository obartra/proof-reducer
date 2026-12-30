# Trim imports

Check direct imports after selecting declarations.

## Run

You can’t combine this option with `--slow` or `--only internal`.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --trim-imports
```

## Check the result

Read `import_trimming` in the report to see which imports changed. The extra rebuild checks import order. The counts cover retained project files and exclude generated entry points.

## Next step

[Option details](https://obartra.github.io/proof-reducer/v/0.10.1/reference/cli/trim/#trim-imports) · [Combine with patch mode](https://obartra.github.io/proof-reducer/v/0.10.1/docs/patches/)
