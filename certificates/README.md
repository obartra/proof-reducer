# Lean 4.36 certificate

This directory contains a [kernel-checked extract](lean436/claim.json) for
`Demo.t`. The original module defines `Demo.base`, `Demo.val` and `Demo.unused`.
The reduced module drops only `Demo.unused`. The statement depends on the first
two definitions. The standalone [Challenge](lean436/Challenge.lean) has a
placeholder proof. Neither submitted proof may contain a placeholder.

Comparator treats entries in `definition_names` as holes whose values can vary.
The generator writes `"definition_names": []` and the verifier requires that exact
empty list, even if the configuration has been rehashed. No definition is left
open. Every definition the statement uses must match the original, both directly
(`Demo.val`) and through another definition (`Demo.base`). Both remain in the
export and the fingerprint record.

Use Python 3.11+, Git and the official Lean 4.36.0 toolchain with Lake on PATH.
Run the commands below from the repository root. Use Linux with working
Bubblewrap user namespaces for the full check. Lake projects can run code.
Review the scripts and use a trusted Git revision as the trust anchor for the
verifier and manifest.

## Check the included certificate

```sh
./certificates/lean436/verify.sh
python3 -m certificates.cases
```

The first command checks the file inventory, hashes and deletion patch. It
builds the original and reduced modules in separate temporary directories,
replays their target exports with stock leanchecker, and runs
`lake comparator --config comparator.json` twice with the same Challenge export.
Require exit zero and a final PASS. The stored kernel result alone makes no
claim about Comparator. The SHA-256 manifest detects changes relative to the
checked-in files. It cannot authenticate a replacement of the whole directory.

The second command generates independent cases in fresh temporary directories.
It prints the command, exit code and diagnostic. Both proofs must be accepted.
Comparator must reject a changed theorem type, separate changes to `Demo.base`
and `Demo.val`, an extra axiom used by the proof, and a proof containing `sorry`.
The shell verifier must reject a changed file, a patch adding text, a missing
hash entry, an altered hash and a rehashed configuration opening `Demo.base`. Each case must build. An unrelated error fails the suite.

To retain the altered bundles, or to run just the build, replay and file
integrity checks without claiming Comparator success, use a fresh directory.

```sh
python3 -m certificates.cases --generate ./altered-certificates
python3 -m certificates.cases --local
python3 -m unittest stage1.test_certificate
```

## Rebuild from the fixture

Use a clean checkout with an empty scratch directory. The shell variable
`work` must remain set through these commands. On macOS, for an external
workspace configure the volume guard before running the trim. The following
example uses Linux.

```sh
set -eu
work="$(mktemp -d)"
cp -R certificates/fixture "$work/input"
git -C "$work/input" init -q
git -C "$work/input" add .
git -C "$work/input" -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm Fixture
python3 -m stage1 trim --project "$work/input" --targets Demo.t \
  --tier kernel --out "$work/run"
python3 -m stage1.statement "$work/run/work" --module Original \
  --target Demo.t --out "$work/statement"
python3 -m stage1.certify "$work/run" \
  --commit b7011fe7012bee0315b9914a88b7ca0f13e63a96 --out "$work/bundle"
cmp "$work/statement/Challenge.lean" "$work/bundle/Challenge.lean"
"$work/bundle/verify.sh"
```

The input commit must be available locally. For a shallow checkout, fetch the
branch history first. The generator reads a trusted local kernel run with its
evidence directory. It checks the fixture sources against the given Git revision
and records log hashes, compiler pin, input revision, removed names, axiom set,
target type and root definition fingerprints. Fresh builds can have different
log hashes. The verifier independently checks the proof exports and the patch.

This generator is scoped to a single dependency-free Lean 4.36.0 module named
`Original`, a single target and whole-line deletions. Statement emission supports
ordinary nonrecursive data definitions and fails on unsupported root
dependencies. This fixture does not certify other projects or Lean versions.

## Experimental project certificates

A project certificate uses the original project as its specification. It needs
no generated Challenge. The verifier fetches a full Git commit from the named
public repository and creates two clean worktrees. Only the second receives
the deletion patch. It builds the modules that own the targets on both sides
and exports the same names from each. Every target in a module shares one
comparison. The required definition hole list is empty.

The original must match the pinned tree before and after export. The verifier
checks the challenge export digest again immediately before comparison.
A changed working tree fails even if Lean could compile it. Each solution
export must pass stock replay and Comparator. The manifest and dependency Git
revisions are checked on each side. Mathlib projects also run the project's
cache command. Pinned dependencies and their build hooks are trusted inputs.
Use a disposable Linux environment and review the repository and the
certificate before running it.

The [PolylogIntegrals certificate](polylog-integrals/) is **an extract for one of sixteen identities**.
It verifies `LeanPolyLog.Proofs.A016` only. The patch can remove other identities.
Use this example to test verification, not to measure savings for the collection.
Run `./certificates/polylog-integrals/verify.sh` on Linux to check it.

From a checkout of this branch, the two-module fixture can be checked with

```sh
./certificates/project-demo/verify.sh
python3 -m certificates.project_cases
```

To recreate it, run the following from the repository root with a fresh output
path. The checkout must contain the requested commit.

```sh
python3 -m stage1.project_certify --checkout . \
  --repo https://github.com/obartra/proof-reducer.git \
  --commit 53618a72d793aea09c6b3228f1ebe3af1c54ee5b \
  --subdir certificates/project-fixture \
  --target Types:Example.box_refl --target Results:Example.result \
  --patch certificates/project-fixture.patch --out ./new-bundle
./new-bundle/verify.sh
```

Supply one `--target Module:Namespace.theorem` per theorem. Patch paths are
relative to the Git root. Only whole-line deletions from ordinary tracked Lean
files in the project are supported. A generated directory is a verification
request. Require the final PASS from a clean run. Trust the pinned verifier and
manifest from a known revision. Neither protects against replacing the entire
bundle. Only Lean 4.36.0 with a committed manifest and Git-pinned packages is
supported by this experimental mode. The project verifier tests code using a
structure, an inductive type, a recursive definition and an instance. The
standalone statement generator remains limited to simple definitions.

Use `python3 certificates/measure.py certificates/project-demo` for timing and
resource observations. Disk growth is sampled on the working volume. The
largest child RSS and sampled aggregate process RSS have different scopes.
Aggregate RSS may count shared pages more than once.
