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
