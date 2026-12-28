# Prepare patches

Keep the original Lake configuration and package layout.

## Run

Start from a clean, committed checkout. Add a keep file if clients depend on other public declarations.

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --emit-patches ./patches
```

## Check the result

The complete series is applied to a private checkout and checked. A subset requires a fresh check. Review the diff and test downstream consumers before merging.

## Next step

Share the actual patch files behind the link. [See an example with 10,874 removals.](https://obartra.github.io/proof-reducer/v/0.9.0/benchmarks/nfweakpartition/)

```sh
proof-reducer report ./project --target Namespace.main --out ./review --profile cleanup
```

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed --emit-patches ./patches --include Namespace.helper
```

Patch output defaults to `cleanup`. Preview it with `report --profile cleanup`. Cleanup considers unused names in families of at least 20 project declarations with the same pattern after replacing runs of digits. Cleanup sets aside names whose last component contains a statement word such as theorem, lemma or claim, and names with at most two letters. This is a naming pattern, not proof that code was generated, so skim each patch before applying it. Use `--include` with an exact name or module for other choices, or `--profile extract` for all eligible declarations. Use `--trim-imports` to check imports even when cleanup selects no declarations. Import changes must pass the full gate. If neither check finds a change, cleanup writes only a report.
