# Trim a Lean project

Choose the theorems you want to keep. `trim` tries removing code they don’t need. Lean checks the result before you get a separate project or patches.

[Quickstart →](https://obartra.github.io/proof-reducer/v/0.10.0/docs/)

[CLI reference](https://obartra.github.io/proof-reducer/v/0.10.0/reference/)

● Retained ◌ Removed ◆ Target

## What you can do

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

Use a trusted project. Lake can run its code. Replace the path and theorem name. Your checkout stays unchanged.

- [Get a smaller project that keeps your theorems `trim`→](https://obartra.github.io/proof-reducer/v/0.10.0/docs/extract/)
- [See what looks unused `report`→](https://obartra.github.io/proof-reducer/v/0.10.0/docs/review/)
- [Make a very large project small enough to build `split`→](https://obartra.github.io/proof-reducer/v/0.10.0/docs/large-projects/)
- [Get a quick list from an existing build `report --fast`→](https://obartra.github.io/proof-reducer/v/0.10.0/docs/review/)
- [Get patches for your own project `trim --emit-patches`→](https://obartra.github.io/proof-reducer/v/0.10.0/docs/patches/)
- [Remove unneeded imports as well `trim --trim-imports`→](https://obartra.github.io/proof-reducer/v/0.10.0/docs/imports/)

## What it saves

[More results →](https://obartra.github.io/proof-reducer/v/0.10.0/benchmarks/)

| Four exponentials | Before | After |
| --- | --- | --- |
| Files | 4,808 | 690 |
| Lines of code | 885,399 | 127,507 |

For this theorem, `split` first reduced the number of imported files. Then `trim` removed more code. The file counts show the effect of `split`. The line counts cover both steps.

## What Lean checks

[Verify a result →](https://obartra.github.io/proof-reducer/v/0.10.0/verification/)

When `trim` succeeds, the smaller project builds, Lean’s kernel has checked its proofs again, and your theorems say exactly what they did before with no new axioms.

The result may still contain unused code. Projects that import yours may need names that were removed. [Protect those names](https://obartra.github.io/proof-reducer/v/0.10.0/docs/protect/) and test those projects separately.

[Exact checks](https://obartra.github.io/proof-reducer/v/0.10.0/verification/checks/) · [Limits and trust](https://obartra.github.io/proof-reducer/v/0.10.0/verification/limits/)

## Before you run

[Install proof-reducer →](https://obartra.github.io/proof-reducer/v/0.10.0/docs/)

macOS or Linux, Python 3.11+, Git, curl and tar with zstd. [Check your Lean version](https://obartra.github.io/proof-reducer/v/0.10.0/reference/compatibility/).

A small project takes minutes and a large one takes hours. Keep at least 15 GB of disk space free, and more for a large project. You can [limit the cores and memory](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/trim/#speed-and-limits) it uses.

Building a Lean project can run its code, so only use projects you trust.
