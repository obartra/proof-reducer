"""Run the fixture selectors with per-test timings and a receipt on success."""

import argparse
import json
import os
from pathlib import Path
import sys
from time import perf_counter
import unittest


# The full-tier invocation has always discovered these kernel-only cases.
FULL_TIER_SKIPS = {
    f"stage1.fixture.IntegrationFixtures.{name}"
    for name in (
        "test_completed_cone_resumes_without_reindexing",
        "test_expected_generated_inventory_cross_module_disappearance",
        "test_full_sweep_ilean_mapping_and_required_instance_restore",
        "test_generated_audit_retained_owner_changes",
        "test_generated_audit_retry_reuses_a_stopped_warm_workspace",
        "test_module_pass_removes_unrelated_unbuilt_modules",
        "test_opt_in_probe_reuses_build_and_restores_a_required_instance",
        "test_reference_class_a_affected_batches_share_one_warm_workspace",
        "test_reference_fixpoint_and_atomic_hint_restore",
    )
}


class TimedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.timings = []

    def startTest(self, test):
        self.test_started = perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        timing = {"test": test.id(), "seconds": round(perf_counter() - self.test_started, 3)}
        self.timings.append(timing)
        self.stream.writeln(f"CI_TEST_TIMING {json.dumps(timing)}")
        super().stopTest(test)


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def shard(suite, spec):
    """Take every Nth discovered case, so shards 1/N to N/N cover each case once."""
    part, total = map(int, spec.split("/"))
    if not 1 <= part <= total:
        raise ValueError(f"invalid shard {spec}")
    return unittest.TestSuite(sorted(cases(suite), key=lambda case: case.id())[part - 1 :: total])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    skip_policy = parser.add_mutually_exclusive_group()
    skip_policy.add_argument("--required", action="store_true", help="Fail on any skipped case")
    skip_policy.add_argument(
        "--full-tier", action="store_true", help="Allow the existing kernel-only exclusions"
    )
    parser.add_argument("--shard", metavar="K/N", help="Run one deterministic part of the selected cases")
    parser.add_argument("selectors", nargs="+")
    args = parser.parse_args()

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    suite = unittest.defaultTestLoader.loadTestsFromNames(args.selectors)
    if args.shard:
        suite = shard(suite, args.shard)
    started = perf_counter()
    result = unittest.TextTestRunner(verbosity=2, resultclass=TimedResult).run(suite)
    elapsed = perf_counter() - started

    problems = []
    skipped = {test.id() for test, _ in result.skipped}
    if not any(timing["test"] not in skipped for timing in result.timings):
        problems.append("No test cases completed without skipping.")
    if args.required or args.full_tier:
        allowed = FULL_TIER_SKIPS if args.full_tier else set()
        problems.extend(
            f"Required case skipped: {test.id()} ({reason})"
            for test, reason in result.skipped
            if test.id() not in allowed
        )
    passed = result.wasSuccessful() and not problems
    for problem in problems:
        print(problem, file=sys.stderr)

    if summary_path := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary_path, "a", encoding="utf-8") as summary:
            state = "passed" if passed else "failed"
            print(f"### {', '.join(args.selectors)}", file=summary)
            print(
                f"\n**{state.capitalize()}** · {result.testsRun} cases · "
                f"{len(result.skipped)} skipped · {elapsed:.1f} s including suite setup and teardown\n",
                file=summary,
            )
            print("| Slowest cases | Seconds |\n| --- | ---: |", file=summary)
            for timing in sorted(result.timings, key=lambda row: row["seconds"], reverse=True)[:10]:
                print(f"| `{timing['test']}` | {timing['seconds']:.3f} |", file=summary)
            for problem in problems:
                print(f"\n{problem}", file=summary)

    if passed and (output_path := os.getenv("GITHUB_OUTPUT")):
        with open(output_path, "a", encoding="utf-8") as output:
            print("passed=true", file=output)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
