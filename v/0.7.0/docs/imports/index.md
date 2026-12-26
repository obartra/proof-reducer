# Trim imports

Check direct imports after selecting declarations.

## Run

Use the default planner. This option conflicts with `--slow` and `--only internal`.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --trim-imports
```

## Check the result

Inspect `import_trimming` in the run report. The extra rebuild checks import order. The counts cover retained project files and exclude generated entry points.

## Next step

[Option details](https://obartra.github.io/proof-reducer/v/0.7.0/reference/cli/trim/#trim-imports) · [Combine with patch mode](https://obartra.github.io/proof-reducer/v/0.7.0/docs/patches/)
