# Limits

A proof by `simp` can depend on a lemma whose name never appears in the source. `trim` follows the elaborated proof term. It won’t rewrite the proof to avoid a dependency, and it can leave unused declarations behind.

## Protected declarations

`trim` keeps the theorems you name, the declarations in your keep file and their compiled dependencies. It also keeps unfamiliar syntax and commands it can’t trace to source. It treats instances, scoped commands and initialization conservatively.

An attribute alone doesn’t always protect a definition. For example, `trim` can remove an unused definition marked `inline`. It leaves unfamiliar wrappers intact.

[How to write a keep file →](https://obartra.github.io/proof-reducer/v/0.6.0/docs/configuration/)

## Definitions in other packages

The definition check covers data and computational helpers in your own package that the theorem depends on. If your project imports Mathlib, for example, the check relies on the pinned Mathlib revision. It doesn’t hash the bodies of Mathlib definitions. The axiom audit follows references into other packages. [Replay coverage](https://obartra.github.io/proof-reducer/v/0.6.0/reference/compatibility/) depends on the Lean version.

[Definition and proof checks →](https://obartra.github.io/proof-reducer/v/0.6.0/verification/checks/)

## Compiler support

The supported Lean versions are [4.33.0-rc2, 4.33.0, 4.33.1, 4.34.1, 4.35.0, 4.36.0 and 4.37.0-rc1](https://github.com/obartra/proof-reducer/blob/e405ccf80cd9a91a33854318e5fde1083c1a2776/README.md#install-and-commands). If the version in `lean-toolchain` differs, the run stops before copying any source.

[Lean versions and Comparator support →](https://obartra.github.io/proof-reducer/v/0.6.0/reference/compatibility/)

## Time, memory and storage

The zeta23 run used up to [26 GiB RSS](https://github.com/obartra/proof-reducer/blob/e405ccf80cd9a91a33854318e5fde1083c1a2776/README.md#install-and-commands). The hard limit is [36 GiB RSS](https://github.com/obartra/proof-reducer/blob/e405ccf80cd9a91a33854318e5fde1083c1a2776/README.md#status-and-limits). Cache misses can trigger large builds.

The tool requires at least [15 GB internal / 60 GB external](https://github.com/obartra/proof-reducer/blob/e405ccf80cd9a91a33854318e5fde1083c1a2776/README.md#status-and-limits) of free space, plus room to shut down safely. Check the [disk policy](https://github.com/obartra/proof-reducer/blob/e405ccf80cd9a91a33854318e5fde1083c1a2776/docs/METHOD.md#bounded-disk-use) before a long run.

If time runs short, `trim` may skip a deletion to leave enough time for the final build and checks. That can leave you with an empty diff.

## Untrusted submissions

Lake hooks and project files can execute code. Only run `trim` on projects you trust. For an unfamiliar submission, get the statement independently and set up an isolated environment before running anything.

[Review a submission →](https://obartra.github.io/proof-reducer/v/0.6.0/verification/)
