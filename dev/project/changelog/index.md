# Changelog

Current release · [v0.8.1](https://github.com/obartra/proof-reducer/releases/tag/v0.8.1) · [Full changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)

## [v0.8.1](https://github.com/obartra/proof-reducer/tree/v0.8.1)

Fixes two false rejections in `trim` on projects that unfold definitions from other modules.

[Changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)

## [v0.8.0](https://github.com/obartra/proof-reducer/tree/v0.8.0)

Adds `split`, which cuts the files that one module imports without building the project.

[Changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)

## [v0.7.1](https://github.com/obartra/proof-reducer/tree/v0.7.1)

Adds `--lake-update` for projects whose `lake update` hook patches their dependencies.

[Changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)

## [v0.7.0](https://github.com/obartra/proof-reducer/tree/v0.7.0)

Corrects the target statement check, which now compares complete compiled types. Lean 4.33 and 4.34 runs also replay every import of the target modules. Use this release or later to check statements.

[Changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)

## [v0.6.0](https://github.com/obartra/proof-reducer/tree/v0.6.0)

Patch output now defaults to `cleanup`. Use `--profile extract` for broader removal. Certificate verification is experimental.

[Changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)

## [v0.5.1](https://github.com/obartra/proof-reducer/tree/v0.5.1)

Use `trim --trim-imports` to remove redundant direct imports after declaration selection. The full result must pass the kernel gate.

[Release notes ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/releases/v0.5.1.md)

## [v0.5.0](https://github.com/obartra/proof-reducer/tree/v0.5.0)

Check declarations inside nested `open`, `omit` and `set_option` commands.

[Release notes ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/releases/v0.5.0.md)

## [v0.4.1](https://github.com/obartra/proof-reducer/tree/v0.4.1)

Made root-package analysis the default for `report --fast`. Use `--no-root-analysis` to select the previous implementation.

[Release notes ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/releases/v0.4.1.md)

## [v0.4.0](https://github.com/obartra/proof-reducer/tree/v0.4.0)

Added `--root-analysis` as an option for fast reports.

[Release notes ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/releases/v0.4.0.md)

## [v0.3.1](https://github.com/obartra/proof-reducer/tree/v0.3.1)

Allowed `trim` to remove unused definitions marked `@[inline]`, `@[expose]` or `@[specialize]` when the other checks pass.

[Release notes ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/releases/v0.3.1.md)

## [v0.3.0](https://github.com/obartra/proof-reducer/tree/v0.3.0)

Combined compiled and source references in the default deletion plan. The `--slow` flag retains the previous algorithm.

[Release notes ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/releases/v0.3.0.md)

## [v0.2.0](https://github.com/obartra/proof-reducer/tree/v0.2.0)

Added `report`, keep files and the option to write deletion patches.

[Changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)

## [v0.1.1](https://github.com/obartra/proof-reducer/tree/v0.1.1)

Corrected spacing in the documentation and split the test suite into separate jobs.

[Changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)

## [v0.1.0](https://github.com/obartra/proof-reducer/tree/v0.1.0)

Introduced `trim` with checkpoints for interrupted runs.

[Changelog ↗](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/CHANGELOG.md)
