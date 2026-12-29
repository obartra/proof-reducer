"""Run the fixture selectors with per-test timings and a receipt on success."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter
import unittest


ROOT = Path(__file__).resolve().parents[2]
# Every test that needs Lean, for each supported version. The parts of a run split this list.
NATIVE = [
    "stage1.fixture.IntegrationFixtures",
    "stage1.fixture.StreamFixture",
    "stage1.test_wrappers.NativeWrappers",
    "stage1.test_mutual",
    "stage1.test_import_headers",
    "stage1.test_import_patch",
    "stage1.test_v01",
    "stage1.test_categories.NativeCategoryReportTests",
    "stage1.test_aggressive.NativeAggressiveReportTests",
    "stage1.test_root_analysis.NativeRootAnalysisTests",
    "stage1.test_dependency_setup.NativeDependencySetupTests",
    "stage1.test_split.NativeSplitTests",
    "stage1.test_merged.NativeMergedTests",
    "stage1.test_registrations.NativeRegistrationTests",
    "stage1.test_leftovers.NativeLeftoverTests",
    "stage1.test_empty_files.NativeEmptyFileTests",
    "stage1.test_quick.NativeQuickTests",
    "stage1.test_dependency_audit.NativeDependencyIdentityTests",
]
# A short selection for versions of Lean that share their code path with a fully tested one.
# It has a normal, a quick and a low-level trim, a rejected change, and tests that read compiled files.
SMOKE = [
    "stage1.fixture.IntegrationFixtures.test_exact_trim_and_restore",
    "stage1.fixture.IntegrationFixtures.test_compiled_index_retains_both_generated_theorem_copies",
    "stage1.fixture.StreamFixture",
    "stage1.test_wrappers.NativeWrappers",
    "stage1.test_mutual",
    "stage1.test_import_headers",
    "stage1.test_v01.NativePackageDirectoryTests",
    "stage1.test_categories.NativeCategoryReportTests",
    "stage1.test_aggressive.NativeAggressiveReportTests",
    "stage1.test_root_analysis.NativeRootAnalysisTests",
    "stage1.test_split.NativeSplitTests",
    "stage1.test_merged.NativeMergedTests.test_removal_that_renumbers_generated_proofs_passes_the_whole_gate",
    "stage1.test_merged.NativeMergedTests.test_lean_reports_a_definition_that_uses_a_private_splitter",
    "stage1.test_quick.NativeQuickTests.test_quick_checks_the_result_and_is_not_a_full_baseline",
    "stage1.test_dependency_audit.NativeDependencyIdentityTests.test_all_compiled_payload_fields_compare_without_record_beq",
    "stage1.test_dependency_audit.NativeDependencyIdentityTests.test_changed_kept_data_instance_fails_real_gate",
    "stage1.test_dependency_audit.NativeDependencyIdentityTests.test_independent_modules_with_duplicate_names_keep_separate_kernel_contexts",
    "stage1.test_dependency_audit.NativeDependencyIdentityTests.test_large_shared_expression_dag_preserves_hash_and_reuses_nodes",
    "stage1.test_dependency_audit.NativeDependencyIdentityTests.test_root_scope_excludes_core_hashes_but_keeps_full_axiom_walk",
]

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


def expected_seconds():
    """Usual time of each native test. Lean 4.34 and earlier replay the core library in every gate."""
    from stage1.adapter import PIN, replays_fresh

    column = 0 if replays_fresh(os.getenv("STAGE1_FIXTURE_PIN", PIN)) else 1
    rows = json.loads(Path(__file__).with_name("timings.json").read_text())
    # A new test has no time yet. Assume a minute, unless it is one of the many small packaging tests.
    return lambda name: rows[name][column] if name in rows else (0 if ".PackagingTests." in name else 60)


def shard(names, spec, seconds):
    """Give each test, longest first, to the part with the least work. Every test goes to one part."""
    part, total = map(int, spec.split("/"))
    if not 1 <= part <= total:
        raise ValueError(f"invalid shard {spec}")
    parts = [[0, index, []] for index in range(total)]
    for name in sorted(set(names), key=lambda name: (-seconds(name), name)):
        lightest = min(parts, key=lambda row: row[:2])
        lightest[0] += seconds(name)
        lightest[2].append(name)
    return parts[part - 1][2]


def run_here(suite):
    result = unittest.TextTestRunner(verbosity=2, resultclass=TimedResult).run(suite)
    return dict(
        run=result.testsRun,
        passed=result.wasSuccessful(),
        skipped=[[test.id(), reason] for test, reason in result.skipped],
        timings=result.timings,
    )


def run_apart(names, jobs, seconds):
    """Run each test in its own process, several at a time. The quick ones share a process."""
    order = sorted(names, key=lambda name: (-seconds(name), name))
    quick = [name for name in order if seconds(name) < 2]
    groups = [[name] for name in order if seconds(name) >= 2] + ([quick] if quick else [])
    total = dict(run=0, passed=True, skipped=[], timings=[])
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(jobs) as pool:

        def start(index, group):
            report = Path(folder, f"{index}.json")
            command = [sys.executable, __file__, "--report", str(report), *group]
            done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            row = json.loads(report.read_text()) if report.is_file() else {}
            return group, done, row

        for future in as_completed([pool.submit(start, *item) for item in enumerate(groups)]):
            group, done, row = future.result()
            print(done.stdout, end="", flush=True)
            # A process that stops early, or runs another number of tests, is a failure.
            complete = row.get("run") == len(group) == len(row["timings"])
            if not complete:
                print(f"No complete result for {', '.join(group)} (exit code {done.returncode})", flush=True)
            total["passed"] &= complete and row["passed"] and done.returncode == 0
            total["run"] += row.get("run", 0)
            total["skipped"] += row.get("skipped", [])
            total["timings"] += row.get("timings", [])
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    skip_policy = parser.add_mutually_exclusive_group()
    skip_policy.add_argument("--required", action="store_true", help="Fail on any skipped case")
    skip_policy.add_argument(
        "--full-tier", action="store_true", help="Allow the existing kernel-only exclusions"
    )
    suites = parser.add_mutually_exclusive_group()
    suites.add_argument("--native", action="store_true", help="Select every native test")
    suites.add_argument("--smoke", action="store_true", help="Select the short list of native tests")
    parser.add_argument("--shard", metavar="K/N", help="Run one deterministic part of the selected cases")
    parser.add_argument("--jobs", type=int, default=1, help="Run this many tests at the same time")
    parser.add_argument("--report", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("selectors", nargs="*")
    args = parser.parse_args()
    selectors = [*(NATIVE if args.native else SMOKE if args.smoke else ()), *args.selectors]
    if not selectors:
        parser.error("name a test, or use --native or --smoke")

    sys.path.insert(0, str(ROOT))
    suite = unittest.defaultTestLoader.loadTestsFromNames(selectors)
    if args.report:
        result = run_here(suite)
        args.report.write_text(json.dumps(result))
        return 0 if result["passed"] else 1
    started = perf_counter()
    if args.shard or args.jobs > 1:
        # A selector that can't load must fail here, before the names go to other processes.
        if unittest.defaultTestLoader.errors:
            sys.exit("\n".join(unittest.defaultTestLoader.errors))
        seconds = expected_seconds()
        names = [case.id() for case in cases(suite)]
        names = shard(names, args.shard or "1/1", seconds)
        result = run_apart(names, args.jobs, seconds)
    else:
        result = run_here(suite)
    elapsed = perf_counter() - started

    problems = []
    skipped = {name for name, _ in result["skipped"]}
    if not any(timing["test"] not in skipped for timing in result["timings"]):
        problems.append("No test cases completed without skipping.")
    if args.required or args.full_tier:
        allowed = FULL_TIER_SKIPS if args.full_tier else set()
        problems.extend(
            f"Required case skipped: {name} ({reason})" for name, reason in result["skipped"] if name not in allowed
        )
    passed = result["passed"] and not problems
    for problem in problems:
        print(problem, file=sys.stderr)
    title = ", ".join(selectors)
    if args.native or args.smoke:
        title = f"{'Native' if args.native else 'Smoke'} tests, part {args.shard or '1/1'}"
    print(f"{'Passed' if passed else 'Failed'}: {title}. {result['run']} cases in {elapsed:.0f} s", flush=True)

    if summary_path := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary_path, "a", encoding="utf-8") as summary:
            state = "passed" if passed else "failed"
            print(f"### {title}", file=summary)
            print(
                f"\n**{state.capitalize()}** · {result['run']} cases · "
                f"{len(result['skipped'])} skipped · {elapsed:.1f} s including suite setup and teardown\n",
                file=summary,
            )
            print("| Slowest cases | Seconds |\n| --- | ---: |", file=summary)
            for timing in sorted(result["timings"], key=lambda row: row["seconds"], reverse=True)[:10]:
                print(f"| `{timing['test']}` | {timing['seconds']:.3f} |", file=summary)
            for problem in problems:
                print(f"\n{problem}", file=summary)

    if passed and (output_path := os.getenv("GITHUB_OUTPUT")):
        with open(output_path, "a", encoding="utf-8") as output:
            print("passed=true", file=output)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
