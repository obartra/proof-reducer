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

Share the actual patch files behind the link. [See the SardMoreira example.](https://obartra.github.io/proof-reducer/v/0.5.1/benchmarks/sardmoreira/)
