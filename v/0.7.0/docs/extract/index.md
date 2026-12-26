# Extract a proof

Pass one or more fully qualified theorem names. Each target adds its dependencies to the result.

## Run

Replace the path and names. Omit the second target for a single theorem. For a monorepo, add `--subdir lean` if the package is under `lean/`.

```sh
proof-reducer trim ./project --target Namespace.main --target Namespace.other --out ./trimmed
```

## Check the result

Look for `kernel tier passed`. Inspect `./trimmed.proof-reducer/report.json`. Keep the state directory and the output symlink together.

## Next step

To share the project, copy the files behind the symlink to a clean directory and build there. [Check a submission.](https://obartra.github.io/proof-reducer/v/0.7.0/verification/)
