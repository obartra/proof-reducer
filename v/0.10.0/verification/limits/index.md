# Limits

`trim` only deletes. It never rewrites a proof to need less, and it can leave some unused code behind.

## What it always keeps

The theorems you name, the names in your keep file and everything they depend on. It also keeps syntax it doesn’t recognize, and it’s cautious with instances, attributes and code that runs at startup.

[How to write a keep file →](https://obartra.github.io/proof-reducer/v/0.10.0/docs/configuration/)

## Other packages

The check on definitions covers your own project. For Mathlib and other dependencies, it relies on the exact version your project specifies. The axiom check does follow proofs into other packages.

[Definition and proof checks →](https://obartra.github.io/proof-reducer/v/0.10.0/verification/checks/)

## Lean versions

It works with Lean 4.32.0, 4.33.0-rc1, 4.33.0-rc2, 4.33.0, 4.33.1, 4.34.0-rc1, 4.34.0-rc2, 4.34.0, 4.34.1, 4.35.0-rc2, 4.35.0-rc3, 4.35.0-rc4, 4.35.0, 4.36.0-rc1, 4.36.0-rc2, 4.36.0, 4.37.0-rc1, 4.37.0-rc2, 4.37.0 and 4.37.1. If your `lean-toolchain` file names another version, it stops before it copies anything.

[Supported Lean versions →](https://obartra.github.io/proof-reducer/v/0.10.0/reference/compatibility/)

## Time, memory and disk

Expect minutes for a small project and hours for a large one. Keep at least 15 GB of disk space free, and more for a large project. See the [disk rules](https://github.com/obartra/proof-reducer/blob/4908b6c632cc09eaf96c2d2f77b0855cc77b60e6/docs/METHOD.md#bounded-disk-use) before a long run.

If time runs short, `trim` may leave out some removals so that it can finish the final checks. You could end up with no changes at all.

## Code you don’t trust

Building a Lean project can run its code. Only use `trim` on projects you trust. For anything else, set up an isolated machine first and get the statement from a separate source.

[Review a submission →](https://obartra.github.io/proof-reducer/v/0.10.0/verification/)
