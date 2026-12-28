# Trim a Lean project

Name the theorems you want to keep, and remove the code they don’t use. You get a smaller project, or patches for your own. Lean checks the result.

[Quickstart →](https://obartra.github.io/proof-reducer/v/0.9.0/docs/)

[CLI reference](https://obartra.github.io/proof-reducer/v/0.9.0/reference/)

● Retained ◌ Removed ◆ Target

## What you can do

```sh
proof-reducer trim ./project --target Namespace.main --out ./trimmed
```

The result goes in a new folder. Your own project never changes.

- [Get a smaller project that keeps your theorems `trim`→](https://obartra.github.io/proof-reducer/v/0.9.0/docs/extract/)
- [See what looks unused `report`→](https://obartra.github.io/proof-reducer/v/0.9.0/docs/review/)
- [Make a very large project small enough to build `split`→](https://obartra.github.io/proof-reducer/v/0.9.0/docs/large-projects/)
- [Get a quick list from an existing build `report --fast`→](https://obartra.github.io/proof-reducer/v/0.9.0/docs/review/)
- [Get patches for your own project `trim --emit-patches`→](https://obartra.github.io/proof-reducer/v/0.9.0/docs/patches/)
- [Remove unneeded imports as well `trim --trim-imports`→](https://obartra.github.io/proof-reducer/v/0.9.0/docs/imports/)

## What it saves

[More results →](https://obartra.github.io/proof-reducer/v/0.9.0/benchmarks/)

| Four exponentials | Before | After |
| --- | --- | --- |
| Files | 4,808 | 690 |
| Lines of code | 885,399 | 127,507 |

One theorem taken out of a library of more than 200,000 files. The first column counts only the files that the theorem imports.

## What Lean checks

[Verify a result →](https://obartra.github.io/proof-reducer/v/0.9.0/verification/)

When `trim` succeeds, the smaller project builds, Lean’s kernel has checked its proofs again, and your theorems say exactly what they did before with no new axioms.

It only deletes code, so proofs stay as they were. Some unused code can remain. If other projects use yours, list the names they need in a keep file.

[Exact checks](https://obartra.github.io/proof-reducer/v/0.9.0/verification/checks/) · [Limits and trust](https://obartra.github.io/proof-reducer/v/0.9.0/verification/limits/)

## Before you run

[Install proof-reducer →](https://obartra.github.io/proof-reducer/v/0.9.0/docs/)

macOS or Linux, Python 3.11+, Git, curl and tar with zstd. [Check your Lean version](https://obartra.github.io/proof-reducer/v/0.9.0/reference/compatibility/).

A small project takes minutes and a large one takes hours. Keep at least 15 GB of disk space free, and more for a large project. You can [limit the cores and memory](https://obartra.github.io/proof-reducer/v/0.9.0/reference/cli/trim/#speed-and-limits) it uses.

Building a Lean project can run its code, so only use projects you trust.
