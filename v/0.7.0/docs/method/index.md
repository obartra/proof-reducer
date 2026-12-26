# How trim works

Start with the target’s transitive imports. Remove declarations in batches, restore failed edits and check the resulting project.

## The original project

Start with the [Batteries commit](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/RESULTS.md#pins-and-targets) and the fully qualified theorem name. Before deleting anything, `trim` builds a private copy of the library and records the theorem’s elaborated type and defining module.

Review the pinned source before running this command. Lake hooks can execute code.

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5    --target 'List.headD_eq_head?' --out ./batteries-trimmed
```

## Following imports

Starting from the module that defines the theorem, `trim` follows imports recursively. The modules it reaches, including the starting module, form the import closure .

By default, `trim` drops the package’s source files outside that closure. The Batteries example kept 1 of 270 package modules. Patch mode keeps the original file layout.

## Deleting declarations

A single Lean definition can generate several declarations. Before deleting the definition, `trim` checks for references to those declarations in the code it intends to keep.

Those references don’t capture every use of notation or an open namespace. If a batch of deletions breaks the build, `trim` splits the batch and retries smaller groups.

## Checking the result

The reduced project must build with exactly the planned edits. Lean’s kernel checks the [replay scope for the selected compiler](https://obartra.github.io/proof-reducer/v/0.7.0/reference/compatibility/). The tool checks the axioms, compares the targets with the original statements and modules, and checks the data definitions they depend on.

In patch mode, `trim` also applies the full series to a clean checkout and checks that copy.

[Method ↗](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/METHOD.md)

[Checks and exceptions →](https://obartra.github.io/proof-reducer/v/0.7.0/verification/checks/)
