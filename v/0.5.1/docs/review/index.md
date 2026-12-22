# Find unused declarations

Start with a report if you want to inspect candidates before changing any files.

## Run

A full report builds the baseline. Add `--fast` only after building the local checkout. Fast mode trusts existing compiled data.

```sh
proof-reducer report ./project --target Namespace.main --out ./review
```

## Check the result

Open `review/report.md` for names and source spans. Use `review/report.json` for automation. A candidate may still be needed by elaboration.

## Next step

[Test deletions in patch mode](https://obartra.github.io/proof-reducer/v/0.5.1/docs/patches/) or [restrict the search to private commands.](https://obartra.github.io/proof-reducer/v/0.5.1/docs/protect/)
