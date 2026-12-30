# Verify a result

First compare the theorem with a statement you trust. A valid proof of a different statement won’t answer your question.

## Check the name and statement

Compare the assumptions and conclusion side by side. Even identical text can refer to different definitions, so continue with the checks below.

Don’t build an untrusted submission.  Lake hooks can run arbitrary code. First follow [Comparator’s isolation requirements](https://github.com/leanprover/comparator#readme) in a clean environment.

## Build and replay

Compare the report’s theorem names, Lean version and dependency revisions with the original commit you trust. For patches, apply the complete series to a clean checkout of that commit. For a trusted reduced project, make a working copy. Run the commands below in its root directory with Lake and the matching Lean toolchain. Replace `MyProject.Main` with the module containing your target. Repeat for each target module.

```sh
lake build &&
lake env leanchecker -v --fresh MyProject.Main
```

Stop if either command fails. The bundled [leanchecker](https://github.com/leanprover/lean4checker#readme) replays declarations and imports in a fresh environment. Look for `replaying MyProject.Main with --fresh` and a zero exit status. This additional check covers the module and its transitive imports. Stock Lean skips unsafe and partial declarations. The [replay performed by trim](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/stage1/adapter.py) depends on the compiler version. See [which versions check root modules and which check target exports](https://obartra.github.io/proof-reducer/v/0.10.1/reference/compatibility/).

## Inspect the axioms

Save the following as `Audit.lean` in the disposable copy, replacing the example names. Run `lake env lean Audit.lean`.

```lean
import MyProject.Main
#print axioms Namespace.main
```

Reject any axiom outside `propext`, `Classical.choice` and `Quot.sound`. Check every target.

## Compare the statements

Follow the [Comparator setup and trust requirements ↗](https://github.com/leanprover/comparator#readme). Use your independent statement for `Challenge` and the reduced proof for `Solution`. Choose the theorem names and allowed axioms yourself. Check that Comparator supports the toolchain.

Comparator checks the proof against the statement you supplied. It doesn’t check which files changed, which modules define the names or whether the project’s data definitions stayed the same.

## Run records

Check the input and output files against the manifests. The report should identify the compiler revision and the version of the verification rules, and give a result for each target.

The [current release](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install-and-commands) has no `certify` command or statement-only export. Supply your own trusted Comparator challenge.

[Review the kernel checks →](https://obartra.github.io/proof-reducer/v/0.10.1/verification/checks/)[Verification policy ↗](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/docs/GATE.md)
