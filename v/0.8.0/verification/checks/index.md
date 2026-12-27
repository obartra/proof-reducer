# Guarantees

At kernel tier, `trim` preserves the elaborated type and defining module of every target theorem. Code that imports the original library may still depend on declarations removed from the reduced project.

[Gate revision 7 ↗](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/GATE.md) [Supported Lean pins →](https://obartra.github.io/proof-reducer/v/0.8.0/reference/compatibility/)

## Fresh build

Before editing, `trim` records the source, compiler, dependency revisions and theorem types. It builds the reduced project with `lake build` and checks the changes against the planned edits. Compiled records it can’t classify must match exactly.

## Kernel replay

On supported Lean 4.33 and 4.34 pins, the gate replays the root modules and then runs a fresh replay of every target module and all its imports. Lean 4.35 through 4.37 pins replay target exports. See the [exact pins and replay scope](https://obartra.github.io/proof-reducer/v/0.8.0/reference/compatibility/). On those versions, [run a fresh replay](https://obartra.github.io/proof-reducer/v/0.8.0/verification/) of each target module to check all its imports.

## Axiom audit

Only `propext`, `Classical.choice` and `Quot.sound` are allowed. Even an indirect use of `sorryAx` causes `trim` to fail.

## Exact statements

The same identifier can resolve to different definitions after an import changes. Comparing the source text would miss that change. `trim` compares each target’s complete compiled type, universe parameters and kind. Releases before v0.7.0 compared printed statements, which Lean shortens when terms are nested deeply.

## Definition identity

For each target, `trim` compares hashes of the types and bodies of the data definitions it uses, including computational helpers. This comparison covers the project’s own package. It excludes the bodies of definitions in pinned dependencies.

An auxiliary proof may change or disappear. Lean’s kernel must establish that its type is a proposition in each project where it occurs. The target statements must still agree exactly.

## Reports, patches and Comparator

In patch mode, `trim` applies all the patches to a clean copy of the original commit. The files must match the checked result and pass the checks again. If you apply only some patches, you’ll need to check that combination yourself.

`report` checks the original project only. `report --fast` skips that check too.

The full tier requires a separate check with Comparator against a trusted challenge for the same targets. The [4.34.1 and 4.35.0 fixtures](https://github.com/obartra/proof-reducer/blob/7d216a49c4dabd4d222ffa144685b8dc9e0b4b78/docs/GATE.md) demonstrate the setup.

A successful run gives no guarantee of minimality.

[Verify a result →](https://obartra.github.io/proof-reducer/v/0.8.0/verification/)[Limits and memory](https://obartra.github.io/proof-reducer/v/0.8.0/verification/limits/)
