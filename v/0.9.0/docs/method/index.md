# How trim works

It starts from the theorems you name, finds everything they depend on, removes the rest and has Lean check what’s left.

## The original project

`trim` works on its own copy. It builds that copy and records the exact statement of each theorem before it removes anything.

Look over a project before you run this on it. Building a Lean project can run its code.

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5    --target 'List.headD_eq_head?' --out ./batteries-trimmed
```

## Files

Starting from the file that holds the theorem, `trim` follows every import. Files that it never reaches are left out. Patches keep the original files in place.

## Declarations

Inside the remaining files, it removes the definitions and lemmas that neither the theorems nor the remaining code use. One Lean definition can create several hidden helpers, so `trim` looks for uses of those too.

Some uses are hard to see, such as notation. If a group of removals breaks the build, `trim` splits the group and tries smaller ones.

## Checking the result

The result has to build with exactly the planned removals. Lean’s kernel then [checks the proofs again](https://obartra.github.io/proof-reducer/v/0.9.0/reference/compatibility/). The tool also confirms that the statements haven’t changed and that no new axioms appear.

For patches, it applies the whole set to a clean copy of your project and checks that.

[Technical details ↗](https://github.com/obartra/proof-reducer/blob/e0d2ad8b608129045ba154bd98482eba8bde98a7/docs/METHOD.md)

[Checks and exceptions →](https://obartra.github.io/proof-reducer/v/0.9.0/verification/checks/)
