# Verify a result

You can replay a proof without proof-reducer. Compare the theorem with a trusted copy of the original statement to check what it proves.

Don’t build an untrusted submission.  Lake hooks can run arbitrary code. First follow [Comparator’s isolation requirements](https://github.com/leanprover/comparator#readme) in a clean environment.

## Start with the original commit

Check out the original project from a source you trust. Compare its theorem names, Lean version and dependency revisions with the supplied report. If you received patches, apply the entire series to a clean checkout of that commit.

## Build and replay

For trusted code, make a working copy of the reduced project. Run the commands below in its root directory with Lake and the matching Lean toolchain. Replace `MyProject.Main` with the module containing your target. Repeat for each target module.

```sh
lake build &&
lake env leanchecker -v --fresh MyProject.Main
```

Stop if either command fails. The bundled [leanchecker](https://github.com/leanprover/lean4checker#readme) replays declarations and imports in a fresh environment. Look for `replaying MyProject.Main with --fresh` and a zero exit status. This additional check covers the module and its transitive imports. Stock Lean skips unsafe and partial declarations. The [replay performed by trim](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/stage1/adapter.py) depends on the compiler version. See [which versions check root modules and which check target exports](https://obartra.github.io/proof-reducer/v/0.7.0/reference/compatibility/).

## Inspect the axioms

Save the following as `Audit.lean` in the disposable copy, replacing the example names. Run `lake env lean Audit.lean`.

```lean
import MyProject.Main
#print axioms Namespace.main
```

Reject any axiom outside `propext`, `Classical.choice` and `Quot.sound`. Check every target.

## Compare the statements

Follow the [Comparator setup and trust requirements ↗](https://github.com/leanprover/comparator#readme). Use your independent statement for `Challenge` and the reduced proof for `Solution`. Choose the theorem names and allowed axioms yourself. Check that Comparator supports the toolchain.

Without a passing comparison, you can’t confirm a full-tier result. Even a pass leaves the source inventory, module ownership and definition hashes to check separately.

## Run records

Check the input and output files against the manifests. The report should identify the compiler revision and the version of the gate policy, and give a result for each target.

The [current release](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/README.md#install-and-commands) has no `certify` command or statement-only export. Supply your own trusted Comparator challenge.

[Read the guarantees →](https://obartra.github.io/proof-reducer/v/0.7.0/verification/checks/)[Gate source ↗](https://github.com/obartra/proof-reducer/blob/f04f8ac76382089bb1655aff101671a7b2f7ece9/docs/GATE.md)
