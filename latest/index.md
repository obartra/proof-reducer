# Trim a Lean project

Keep the theorems you name. Extract a smaller project or generate patches against the original source. Lean checks root modules or a target export, depending on the [compiler version](https://obartra.github.io/proof-reducer/latest/reference/compatibility/).

[Quickstart →](https://obartra.github.io/proof-reducer/latest/docs/)

[CLI reference](https://obartra.github.io/proof-reducer/latest/reference/)

● Retained ◌ Removed ◆ Target [SardMoreira example →](https://obartra.github.io/proof-reducer/latest/benchmarks/sardmoreira/)

## Choose a workflow

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

Use a fresh output path. Your checkout stays unchanged.

- [Extract one or more theorems `trim`→](https://obartra.github.io/proof-reducer/latest/docs/extract/)
- [Review candidate deletions `report`→](https://obartra.github.io/proof-reducer/latest/docs/review/)
- [Split a project that is too large to build `split`→](https://obartra.github.io/proof-reducer/latest/docs/large-projects/)
- [Inspect an existing build `report --fast`→](https://obartra.github.io/proof-reducer/latest/docs/review/)
- [Prepare a patch series `trim --emit-patches`→](https://obartra.github.io/proof-reducer/latest/docs/patches/)
- [Remove redundant imports `trim --trim-imports`→](https://obartra.github.io/proof-reducer/latest/docs/imports/)

## What changed?

`List.headD_eq_head?` in Batteries (`extract`, for this theorem only)

[Reproduce this example →](https://obartra.github.io/proof-reducer/latest/docs/method/)

| Batteries | Before | After |
| --- | --- | --- |
| Package modules | 270 | 1 |
| Tokens in retained files | 7,719 | 5,019 |

Module extraction and declaration removal are separate steps. Counts exclude dependencies and generated entry points.

[Compare projects →](https://obartra.github.io/proof-reducer/latest/benchmarks/)

## What gets checked?

[Verify a result →](https://obartra.github.io/proof-reducer/latest/verification/)

A successful `trim` builds the output, replays proofs, audits axioms and checks target statements and computational definitions.

Proofs are not rewritten. Unused declarations can remain. Downstream clients may need names outside your targets.

[Exact checks](https://obartra.github.io/proof-reducer/latest/verification/checks/) · [Limits and trust](https://obartra.github.io/proof-reducer/latest/verification/limits/)

## Before you run

[Install proof-reducer →](https://obartra.github.io/proof-reducer/latest/docs/)

macOS or Linux, Python 3.11+, Git, curl and tar with zstd. [Check your Lean version](https://obartra.github.io/proof-reducer/latest/reference/compatibility/).

Allow tens of minutes to hours. Free-space floors start at 15 GB internally or 60 GB externally, plus reserves. Memory is capped at 36 GiB. Lake hooks can execute code. Only build trusted inputs.

[Resource settings](https://obartra.github.io/proof-reducer/latest/docs/configuration/) · [Measured runtimes](https://obartra.github.io/proof-reducer/latest/benchmarks/performance/)
