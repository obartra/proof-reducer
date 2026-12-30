# Contributing

Thanks for helping. You don't need to know Lean to work on most of the code, which is Python with no dependencies.

## Ways to help

- **Report a bug.** Use the [bug form](https://github.com/obartra/proof-reducer/issues/new?template=bug.yml) and paste the exact command and its full output.
- **Share a result.** If you ran `trim` on a real project, [tell us how it went](https://github.com/obartra/proof-reducer/issues/new?template=corpus.yml). Small savings and failed runs are useful too.
- **Improve the docs.** The website text is in `site-proposal/`. The technical pages are `docs/METHOD.md` and `docs/GATE.md`.
- **Fix something.** Look through the [open issues](https://github.com/obartra/proof-reducer/issues). For a large change, open an issue first so we can agree on the approach.

The most serious bug is a run that says `kernel tier passed` when it shouldn't. If you find one, please report it even if you can't explain it.

## Set up

You need Python 3.11+ and Git.

```sh
git clone https://github.com/obartra/proof-reducer.git
cd proof-reducer
python3 -m unittest stage1/test_*.py
```

These tests take a few seconds and don't need Lean. Tests that need it are skipped.

To run the command from your checkout, use `python3 -m stage1.cli trim ...`.

## Where things are

| Path | What it holds |
|---|---|
| `stage1/` | The tool and its tests |
| `stage1/adapter.py` | What differs between Lean versions |
| `docs/` | How it works, what it checks and measured results |
| `site-proposal/` | The website |
| `certificates/` | Trimmed proofs that anyone can check again |
| `.github/ci/` | Scripts that CI uses |

## Tests that need Lean

Put the matching Lean toolchain on your `PATH`, then run:

```sh
export STAGE1_FIXTURE_PIN=leanprover/lean4:v4.36.0
export STAGE1_FIXTURE_TIER=kernel
python3 -m unittest -v stage1.fixture.IntegrationFixtures
PROOF_REDUCER_TEST_NATIVE=1 python3 -m unittest -v stage1.test_v01
STAGE1_TEST_STREAM=1 python3 -m unittest -v stage1.fixture.StreamFixture
```

CI runs these on every supported version of Lean, so you don't have to. To run all of them the way CI does, use `python3 .github/ci/run_tests.py --required --native --jobs 3` with the variables from `.github/workflows/stage1-native.yml`. The [CI contract](docs/ci/v1.md) explains each check.

## Open a pull request

1. Work on a branch and keep the change small.
2. Say what the problem was, what happens now and which commands you ran to check it.
3. Add a test. For a bug, it should fail without your fix.
4. Add a line to `CHANGELOG.md` if people who use the tool will notice the change.
5. If you change a workflow, run `actionlint`.

If a check was skipped or you couldn't run it, say so.

### Changes to the checks

These rules protect what a passing run means:

- Never replace a failed check with a weaker claim.
- Target statements must match exactly, and no new axioms are allowed.
- Source edits must be exactly the planned ones. Compiled records that the tool can't classify must match exactly too.
- Every change to code that Lean generated must be recorded with its cause.

### Support a new Lean version

Keep everything specific to a version behind `CompilerSpec` in `stage1/adapter.py`. A new version needs:

- the official commit and SDK hashes
- a check that its metadata format is compatible
- its own kernel job in CI

Don't change a measured project's proofs to make an adapter pass.

### Add a measured result

Include:

- the repository, commit, Lean version and dependency versions
- the exact targets and command
- the size before and after, and what you counted
- which checks passed, with the report
- the time, the peak memory and anything you did by hand

Say which removals were accepted, and which were only candidates, withdrawn or part of a failed run. Don't commit compiled files, caches, secrets, personal paths or large archives.

Building a Lean project can run its code. Use an isolated environment for a project you don't know. The settings in the test fixtures are for throwaway folders, so don't use them on work you want to keep.

## License

Contributions are licensed under [Apache 2.0](LICENSE). Add third-party attributions to [NOTICE](NOTICE) where they apply.
