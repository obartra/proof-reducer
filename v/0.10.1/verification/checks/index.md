# Kernel checks

When you see `kernel tier passed`, Lean has rechecked the proofs. The tool has also confirmed that every target has the same compiled statement and belongs to the same module as before.

[Verification policy ↗](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/docs/GATE.md) [Supported Lean versions →](https://obartra.github.io/proof-reducer/v/0.10.1/reference/compatibility/)

## Can the result build on its own?

Before editing, `trim` records the source, compiler, dependency revisions and theorem types. It builds the reduced project with `lake build` and checks the changes against the planned edits. Compiled records it can’t classify must match exactly.

## Which proofs does Lean check again?

On supported versions from Lean 4.32 through 4.34, Lean checks the project modules and rechecks the imports of each target module in a fresh environment. From Lean 4.35 onward, Lean checks the declarations exported for the targets and the dependencies in that export. See the [checks for your Lean version](https://obartra.github.io/proof-reducer/v/0.10.1/reference/compatibility/). If your version uses exports, [run a fresh replay](https://obartra.github.io/proof-reducer/v/0.10.1/verification/) of each target module to check all its imports.

## Which axioms can the proof use?

Only `propext`, `Classical.choice` and `Quot.sound` are allowed. Even an indirect use of `sorryAx` causes `trim` to fail.

## Does the theorem still say the same thing?

The same identifier can resolve to different definitions after an import changes. Comparing the source text would miss that change. `trim` compares each target’s complete compiled type, universe parameters and kind. Releases before v0.7.0 compared printed statements, which Lean shortens when terms are nested deeply.

## Do the definitions still mean the same thing?

For each target, `trim` compares hashes of the types and bodies of the data definitions it uses, including computational helpers. This comparison covers the project’s own package. It excludes the bodies of definitions in external dependencies.

An auxiliary proof may change or disappear. Lean’s kernel must establish that its type is a proposition in each project where it occurs. The target statements must still agree exactly.

## Reports, patches and Comparator

In patch mode, `trim` applies all the patches to a clean copy of the original commit. The files must match the checked result and pass the checks again. If you apply only some patches, you’ll need to check that combination yourself.

`report` checks the original project only. `report --fast` skips that check too.

To compare the result with a statement you supply independently, run Comparator separately. Passing a Comparator file to `--target` only selects names.

[Verify a result →](https://obartra.github.io/proof-reducer/v/0.10.1/verification/)[Limits and memory](https://obartra.github.io/proof-reducer/v/0.10.1/verification/limits/)
