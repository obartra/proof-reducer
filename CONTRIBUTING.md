# Contributing

Use a branch and a small pull request with the problem, resulting behavior and exact validation commands. Keep compiler-specific details behind `CompilerSpec` and its protocol/metadata interfaces. A new pin needs official commit and SDK hashes, metadata compatibility checks and a separate kernel CI job. Do not change corpus proofs to make an adapter pass.

Python 3.11+ is required. Run the test selectors from the `pure` job in `.github/workflows/stage1-fixtures.yml` to mirror the pure checks. Run `actionlint` to validate the workflows. Run native checks with the matching SDK on PATH:

```sh
export STAGE1_FIXTURE_PIN=leanprover/lean4:v4.36.0
export STAGE1_FIXTURE_TIER=kernel
python3 -m unittest -v stage1.fixture.IntegrationFixtures
PROOF_REDUCER_TEST_NATIVE=1 python3 -m unittest -v stage1.test_v01
STAGE1_TEST_STREAM=1 python3 -m unittest -v stage1.fixture.StreamFixture
```

The public workflow covers five compiler pins and independent full-tier fixtures on Linux. See the [CI verdict contract](docs/ci/v1.md) for shard coverage, check names and timing. Record skipped or unavailable checks honestly. Do not replace a failed gate with a weaker claim. Fixture profiles are for disposable scratch, not retained corpus workspaces. Preserve source exactness, unknown-record exactness, generated audit provenance, axiom limits and exact target statements.

For a new corpus result provide repository/commit, toolchain, dependency pins, exact targets/command, scope before/after, gate tier, report, receipt hashes, time/RSS and every manual intervention. Distinguish candidates, withdrawals, failed runs and accepted removals. Do not commit compiled artifacts, caches, secrets, personal paths or large corpus archives. Corpus projects and their hooks are trusted executable inputs; run unfamiliar inputs in an appropriate isolated environment.

User docs live in `docs/RESULTS.md`, `METHOD.md`, `GATE.md`, `COMPARISON.md`, and `REPORT.md`. Historical technical reports live in `docs/history/`; existing result IDs and receipt hashes are stable. Changes are licensed under Apache 2.0; third-party attributions belong in NOTICE where applicable.
