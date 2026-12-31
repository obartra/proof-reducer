# Checked Mathlib releases

Each file here lists every module of a Mathlib release and the modules that it imports, with a hash of its compiled files. Lean checked all of their proofs in a public run of [check-mathlib.yml](../../.github/workflows/check-mathlib.yml).

`trim --quick` uses these lists on Lean 4.34 and earlier. It compares the Mathlib files in your project with them, and the report says how many match. A file with another hash is trusted as it is, like in any Lean build. The default `trim` doesn't use these lists: it checks everything on your own computer. On Lean 4.35 and later, `--quick` checks the parts of Mathlib that your results need, so there are no lists for those versions.

| Mathlib | Modules | Main check | Run |
| --- | ---: | ---: | --- |
| v4.32.0 | 10,920 | 23 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |
| v4.33.0-rc1 | 10,977 | 28 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |
| v4.33.0-rc2 | 11,015 | 21 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |
| v4.33.0 | 11,024 | 26 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |
| v4.33.1 | 11,024 | 26 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |
| v4.34.0-rc1 | 11,059 | 23 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |
| v4.34.0-rc2 | 11,115 | 32 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |
| v4.34.0 | 11,276 | 33 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |
| v4.34.1 | 11,276 | 26 minutes | [log](https://github.com/obartra/proof-reducer/actions/runs/52989165024) |

Projects can import modules that aren't on a list, for example from another package. The report names those packages.

## Check a list yourself

GitHub signed each file, with the workflow and commit that made it:

```sh
gh attestation verify stage1/checked_mathlib/mathlib-v4.34.1.json.gz -R obartra/proof-reducer
```

To repeat the whole check, install the same version of Lean and run this in a clone of this repository. It downloads Mathlib's compiled files to the first folder, and writes the list to the second:

```sh
python3 .github/ci/check_mathlib.py 4.34.1 /tmp/check /tmp/records
```

The `modules` part has to be the same as in the file here:

```sh
python3 -c "import gzip, json, sys; a, b = (json.loads(gzip.open(p).read())['modules'] for p in sys.argv[1:]); print(a == b)" \
  stage1/checked_mathlib/mathlib-v4.34.1.json.gz /tmp/records/mathlib-v4.34.1.json.gz
```

## What the check does

1. It installs the official Lean archive and checks its hash.
2. It downloads the compiled files that Mathlib publishes for the release.
3. `leanchecker --fresh` starts with an empty kernel and checks every module of Mathlib, Batteries, Aesop, Plausible, ProofWidgets, Qq, `Lean` and `Std`, with everything that they import.
4. Several modules can prove the same theorem, and Lean keeps one copy. Modules with a different copy get a check of their own.
5. It hashes the compiled files before and after. Both must be the same.
