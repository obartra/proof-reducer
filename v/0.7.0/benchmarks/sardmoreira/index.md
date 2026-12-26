# SardMoreira patches

Some of the `extract` patches touched files outside the target’s import closure. Counting the entire package therefore gives a larger reduction than counting the closure alone.

## The target

The figures are for this theorem only . This run kept the following theorem from urkud/SardMoreira . The patches left every file in place and preserved the Lake configuration.

```text
dimH_image_le_sardMoreiraBound_of_finrank_le
```

[Source 2786449d](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#pins-and-targets) · [Lean 4.36.0](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json)

## Why the counts differ

The first row covers files reachable from the theorem’s module. The second covers the entire package.

| Scope | Files | Before | After |
| --- | --- | --- | --- |
| Closure | [19](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) | [40,239](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) | [35,169](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) |
| Package | [23](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) | [43,385](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) | [35,943](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) |

The patches removed [5,070](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#sardmoreira-scope-reconciliation) tokens from the import closure and [7,442](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#sardmoreira-scope-reconciliation) across the package. The remaining [2,372](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#sardmoreira-scope-reconciliation) came from `ConstantRank.lean`, `MeasureNNReal.lean` and `Unused.lean`.

The [original count](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) predates the current definition checks. A [later run](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/releases/v0.4.0.md) applied the patches, passed the updated checks and reproduced the savings.

## The earlier R010 result

The later run removed one more lemma from `ContDiff.lean` than [R010](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#sardmoreira-scope-reconciliation) did. Its output therefore contains [205](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#sardmoreira-scope-reconciliation) fewer tokens than the earlier result.

[Download R010-evidence.tar.gz ↗](https://github.com/obartra/proof-reducer/releases/download/v0.2.0/R010-evidence.tar.gz)

```text
shasum -a 256 R010-evidence.tar.gz
```

Compare the output with the [registry digest](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/results/registry.json). A match confirms the archive bytes only. If the digest differs, stop.

```text
afc6d114193109dd3e3dda632cf99fe8105dbe57c715d54f1a216264650ab40a
```

## Cite a result

For the figures in the table, cite the [token counts](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) and the [verification record](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/v051-import-results.json) together.

Using `extract` in urkud/SardMoreira at [2786449d](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#sardmoreira-scope-reconciliation) (Lean [4.36.0](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json)), the target `dimH_image_le_sardMoreiraBound_of_finrank_le` retained [35,169](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) tokens in its closure. The entire package retained [35,943](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/evidence/unattended-sard-source-scope-metrics.json) tokens.

For the earlier patch series, cite [R010](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#sardmoreira-scope-reconciliation) in the [v0.2.0 evidence release](https://github.com/obartra/proof-reducer/releases/tag/v0.2.0).

[All benchmarks →](https://obartra.github.io/proof-reducer/v/0.7.0/benchmarks/)
