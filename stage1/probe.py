"""Explicit, bounded experiments on conservatively retained declarations.

No baseline build is performed. Every accepted bucket has the ordinary build,
unchanged kernel gate and exact compiled-inventory check. Failed
trials never replace the previous verified workspace.
"""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import shutil
import signal
import sys
import time

from .accounting import PROBE_ORDER, account, affected_counts, disjoint_output, probe_plan, retained_commands
from .adapter import PIN434, PIN434RC2, adapter_for, target_spec
from .core import Edit, overlay, recover
from .retained import load_cone, load_retained
from .runtime import MIN_FREE, BudgetExceeded, CommandFailed, Runner, atomic, manifest, sha


def bucket_selection(value):
    requested = {name.strip() for name in value.split(",")}
    if not requested or not requested <= set(PROBE_ORDER):
        raise argparse.ArgumentTypeError("select comma-separated probe bucket names: " + ", ".join(PROBE_ORDER))
    # Instances remain last regardless of the order supplied on the command line.
    return tuple(bucket for bucket in PROBE_ORDER if bucket in requested)


def accepted_input(previous, baseline, identity, index):
    """Bind a published source to its original plan and completed gate."""
    root = (previous / "result").resolve()
    gate = json.loads((previous / "gate.json").read_text())
    if not gate.get("passed") or json.loads((previous / "identity.json").read_text()) != identity:
        raise ValueError("accepted result identity or gate differs")
    provenance = json.loads((previous / "provenance.json").read_text())["modules"]
    removed = {(r["module"], tuple(d["key"])) for r in provenance for d in r["declarations"]
               if d["status"] == "removed"}
    plan_path = previous / "plan.json"
    plan = json.loads(plan_path.read_text()) if plan_path.exists() else {"edits": []}
    edits = [Edit(e["module"], e["start"], e["end"], tuple(tuple(k) for k in e["keys"]), e["whole"])
             for e in plan["edits"]]
    if plan.get("compiled_family_coverage") in {"expected-generated-v1", "source-exact-generated-audit-v1"}:
        from .expected_inventory import load_publication
        actual = load_publication(previous, index, edits, plan)
        present = {(r["module"], tuple(d["key"])) for r in actual for d in r["declarations"]}
        expected_removed = {(r["module"], tuple(d["key"])) for r in index
                            for d in r["declarations"]} - present
    elif plan.get("compiled_family_coverage") == "global-key":
        keys = {k for e in edits for k in e.keys}
        expected_removed = {(r["module"], tuple(d["key"])) for r in index for d in r["declarations"]
                            if tuple(d["key"]) in keys}
    else:
        edits = [e for e in edits if all((e.module, k) in removed for k in e.keys)]
        expected_removed = {(e.module, k) for e in edits for k in e.keys}
    if removed != expected_removed:
        raise ValueError("accepted removals do not match the retained edit plan")
    expected = dict(identity["files"])
    # Locate root-package source modules through the baseline provenance paths
    # below; callers additionally check the full source manifest after discovery.
    for reference in gate.get("solution_exports", {}).values():
        if sha(previous / "evidence" / reference["path"]) != reference["sha256"]:
            raise ValueError("accepted export changed")
    return root, gate, edits, expected


def run(args):
    from .__main__ import (allocated_bytes, check_inventory, cleanup_candidate,
                           clone_baseline, edit_state, report, target_owners)
    out = disjoint_output(args.out, [args.resume_verified, args.resume_verified / "work",
        args.accepted_run, args.accepted_run / "result", args.reuse_cone_from, args.inventory_from])
    if args.tier != "kernel":
        raise ValueError("retained probe mode currently supports the kernel tier only")
    if (args.accepted_run / "plan.json").exists() and json.loads(
            (args.accepted_run / "plan.json").read_text()).get("compiled_family_coverage") == "global-key":
        raise ValueError("resume a full-sweep family result with sweep, not the legacy bounded probe")
    if out.exists() and any(out.iterdir()):
        raise ValueError("choose an empty probe output; prior evidence is preserved")
    from .__main__ import workspace_policy
    workspace_policy(out)
    out.mkdir(parents=True, exist_ok=True)
    evidence = out / "evidence"
    evidence.mkdir()
    runner = Runner(evidence, args.max_seconds, minimum_free=args.minimum_free_bytes)
    signal.signal(signal.SIGTERM, runner.stop)
    began = time.monotonic()
    targets = json.loads((args.resume_verified / "identity.json").read_text())["targets"]
    baseline, identity, index, trusted = load_retained(args.resume_verified, targets)
    requested, config = target_spec(args.targets, baseline)
    if requested != targets:
        raise ValueError("requested probe targets differ from the retained baseline")
    adapter = adapter_for(baseline, runner, config, targets, args.tier,
                          "bounded opt-in retained-declaration probe" if args.tier == "kernel" else None)
    adapter.fresh_kernel_replay = args.fresh_kernel_replay
    adapter.scope_module = args.scope_module
    if args.fresh_kernel_replay and (adapter.pin not in {PIN434, PIN434RC2} or not args.scope_module):
        raise ValueError("fresh replay requires a scoped Lean 4.34.0-rc2 or 4.34.1 project")
    adapter.closure_build = True
    current, current_gate, fixed, expected = accepted_input(args.accepted_run, baseline, identity, index)
    if current_gate.get("tier") != "kernel":
        raise ValueError("probe cannot downgrade a full-tier retained result; use the full trim path")
    with runner.phase("retained preflight (no baseline build)", 180):
        versions = adapter.preflight(baseline)
        package, paths, roots, packages_dir = adapter.discover(baseline)
    sources = {r["module"]: paths[r["module"]].read_bytes() for r in index}
    for module, data in sources.items():
        rel = paths[module].relative_to(baseline).as_posix()
        expected[rel] = hashlib.sha256(overlay(data, [e for e in fixed if e.module == module])).hexdigest()
    if manifest(current) != expected:
        raise ValueError("published source differs from its verified plan")
    atomic(out / "identity.json", identity)
    (out / "work").symlink_to(baseline, target_is_directory=True)
    atomic(evidence / "baseline.json", trusted)
    reach, cone_receipt = load_cone(args.reuse_cone_from, identity, baseline, "stream", versions)
    commands, references = retained_commands(args.inventory_from, identity, versions)
    for module, reference in references.items():
        if module not in paths or Path(reference["source"]).resolve() != paths[module].resolve():
            raise ValueError("retained inventory source path differs from Lake discovery")
    live = {tuple(k) for k in reach["cone"]}
    possible = {r["module"] for r in index if any(tuple(d["key"]) not in live for d in r["declarations"])}
    affected = affected_counts(index, possible)
    planning_end = min(runner.deadline - args.gate_seconds - args.rebuild_seconds - 120,
                       time.monotonic() + args.plan_seconds)
    new_inventories = 0
    inventory_skips = {}
    for module in sorted(possible - commands.keys(), key=lambda m: (affected[m], m)):
        if affected[module] > args.max_affected_modules:
            inventory_skips[module] = "affected-module budget exceeded"
            continue
        if new_inventories >= args.inspect_modules or time.monotonic() >= planning_end:
            inventory_skips[module] = "bounded new-inventory budget reached"
            continue
        try:
            new_inventories += 1
            with runner.phase("probe source inventory " + module,
                              min(args.inspect_seconds, planning_end - time.monotonic())):
                commands[module] = adapter.inspect(baseline, module, paths[module])
        except (BudgetExceeded, CommandFailed, ValueError) as exc:
            inventory_skips[module] = "source inventory incomplete: " + str(exc)
            runner.check(out)
    old_plan = args.accepted_run / "plan.json"
    reasons = json.loads(old_plan.read_text()).get("retention", {}) if old_plan.exists() else {}
    initial = account(index, reach["cone"], commands, sources, fixed, reasons)
    buckets, limits = probe_plan(index, reach["cone"], commands, sources, initial, fixed,
                                 args.max_probes_per_bucket, args.max_affected_modules)
    buckets = {b: edits if b in args.buckets else [] for b, edits in buckets.items()}
    limits.update(enabled_buckets=list(args.buckets), selected_commands={b: len(v) for b, v in buckets.items()})
    atomic(out / "accounting-before.json", initial)
    atomic(out / "probe-plan.json", {**limits, "edits": {b: [asdict(e) for e in v] for b, v in buckets.items()},
                                    "inventory_evidence": references, "cone": cone_receipt,
                                    "new_inventory_attempts": new_inventories,
                                    "inventory_skips": inventory_skips})
    owners = target_owners(index, targets, config.get("challenge_module") if config else None)
    selected, restored, results = list(fixed), {}, {}
    trials = 0
    fallback = None
    atomic(out / "checkpoint.json", {"phase": "probe", "baseline_passed": True, "complete": False})
    for position, bucket in enumerate(PROBE_ORDER):
        proposals = buckets[bucket]
        stats = {"proposed_commands": len(proposals), "proposed_declarations": sum(len(e.keys) for e in proposals),
                 "accepted_commands": 0, "accepted_declarations": 0, "restored_commands": 0,
                 "status": "no eligible command" if bucket in args.buckets else "excluded by explicit bucket selection"}
        results[bucket] = stats
        if not proposals:
            continue
        if runner.interrupted:
            stats.update(status="skipped: checkpoint stop requested")
            continue
        # Reserve a complete gate before starting another build. The prior
        # accepted workspace is independent of every later failed candidate.
        if (time.monotonic() + args.gate_seconds + args.rebuild_seconds + 10 >= runner.deadline
                or trials >= args.max_trials):
            stats.update(status="skipped: insufficient reserved time or trial budget")
            continue
        trial_out = out / f"bucket-{position:02d}-{bucket}"
        trial_out.mkdir()
        (trial_out / "evidence").mkdir()
        candidate = trial_out / "candidate"
        before = shutil.disk_usage(out).free
        gate = None
        try:
            with runner.phase("warm candidate clone", 600):
                clone = clone_baseline(current, candidate, runner, current / packages_dir, isolate_shared=True)
            candidate_modules = {r["module"]: candidate / paths[r["module"]].relative_to(baseline) for r in index}
            atomic(trial_out / "clone.json", {"clone": clone, "free_before": before,
                   "free_after": shutil.disk_usage(out).free, "allocated_bytes": allocated_bytes(candidate)})

            def attempt(extra, *, verify=False):
                nonlocal trials, gate
                if trials >= args.max_trials:
                    raise BudgetExceeded("probe trial limit reached")
                trials += 1
                runner.check(out)
                active = [*selected, *extra]
                atomic(out / "checkpoint.json", {"phase": "probe", "bucket": bucket, "trial": trials,
                       "active_edits": [asdict(e) for e in active], "complete": False,
                       "last_verified_result": str(current)})
                from .generated_inventory import exact_plan, exact_check
                body_expected = exact_plan(index, active, sources=sources, paths=paths, root=baseline, runner=runner) if verify else None
                if verify:
                    atomic(out / "evidence" / f"body-inventory-{trials:04d}-expected.json", body_expected)
                edit_state(candidate, candidate_modules, sources, active, trial_out / "held")
                ident = f"{trials:04d}"
                try:
                    with runner.phase("candidate rebuild", args.rebuild_seconds):
                        builds = adapter.build(candidate, candidate_modules)
                    if verify:
                        with runner.phase("unchanged candidate gate and compiled inventory", args.gate_seconds):
                            # Reject a wrong generated-family prediction before
                            # spending a full stock replay. The accepted path
                            # still receives every unchanged validity check.
                            inventory_audit = exact_check(index, adapter.index(candidate, candidate_modules), active, body_expected)
                            gate = adapter.gate(candidate, candidate_modules, owners, versions,
                                                baseline=trusted, builds=builds, inventory_audit=inventory_audit)
                            gate = adapter.compare(candidate, baseline, owners, trusted, gate)
                            if gate.get("comparator", {}).get("status") == "failed":
                                raise ValueError("Comparator rejected the probe")
                        atomic(evidence / f"probe-gate-{ident}.json", gate)
                    atomic(evidence / f"trial-{ident}.json", {"passed": True, "verified": verify,
                           "bucket": bucket, "edits": [asdict(e) for e in extra]})
                    return True
                except (BudgetExceeded, CommandFailed, ValueError) as exc:
                    atomic(evidence / f"trial-{ident}.json", {"passed": False, "verified": verify,
                           "bucket": bucket, "reason": str(exc), "edits": [asdict(e) for e in extra]})
                    runner.check(out)
                    return False

            def checkpoint(accepted, rejected):
                atomic(trial_out / "restore.json", {"accepted": [asdict(e) for e in accepted],
                       "restored": [{**asdict(e), "reason": why} for e, why in rejected.items()]})

            accepted, rejected = recover(proposals, attempt, checkpoint)
            if accepted and not attempt(accepted, verify=True):
                accepted, gate_rejected = recover(accepted, lambda e: attempt(e, verify=True), checkpoint)
                rejected.update(gate_rejected)
                # recover can finish on a failing singleton. Reapply and check
                # the final complete accepted subset before publication.
                if accepted and not attempt(accepted, verify=True):
                    rejected.update({e: "final combined gate failed" for e in accepted})
                    accepted = []
            restored.update(rejected)
            if accepted:
                selected.extend(accepted)
                current, current_gate = candidate, gate
                stats.update(status="passed unchanged gate and exact inventory",
                             accepted_commands=len(accepted), accepted_declarations=sum(len(e.keys) for e in accepted))
            else:
                stats["status"] = "all trials restored"
            stats["restored_commands"] = len(rejected)
        except (BudgetExceeded, CommandFailed, ValueError, OSError) as exc:
            stats.update(status="stopped; previous verified result retained", reason=str(exc),
                         withdrawn_unverified_commands=len(proposals))
            restored.update({e: str(exc) for e in proposals})
            fallback = str(exc)
        finally:
            stats.update(free_before=before, free_after=shutil.disk_usage(out).free,
                         minimum_free_bytes=runner.minimum_free_bytes, peak_rss_bytes=runner.peak * 1024)
            atomic(out / "probe-results.json", {"buckets": results, "trials": trials,
                   "last_verified_result": str(current), "wall_seconds": time.monotonic() - began})
            if candidate.exists() and candidate != current:
                cleanup_candidate(candidate, trial_out, baseline)
    (out / "result").symlink_to(current, target_is_directory=True)
    atomic(out / "probe-results.json", {"buckets": results, "trials": trials,
           "last_verified_result": str(current), "wall_seconds": time.monotonic() - began,
           "initial_accepted_commands": len(fixed), "initial_accepted_declarations": sum(len(e.keys) for e in fixed),
           "new_accepted_declarations": sum(v["accepted_declarations"] for v in results.values()),
           "minimum_free_bytes": runner.minimum_free_bytes, "peak_rss_bytes": runner.peak * 1024})
    atomic(out / "plan.json", {"edits": [asdict(e) for e in selected], "retention": reasons})
    report(out, package, index, sources, selected, restored, reasons,
           {**current_gate, "wall_seconds": time.monotonic() - began, "peak_rss_bytes": runner.peak * 1024,
            "probe": results, "minimum_free_bytes": runner.minimum_free_bytes}, fallback, [],
           closure={r["module"] for r in index}, source_paths=paths)
    atomic(out / "accounting-after.json", account(index, reach["cone"], commands, sources, selected, reasons))
    atomic(out / "checkpoint.json", {"phase": "done", "complete": True, "baseline_passed": True,
           "result": str(current), "trials": trials, "fallback": fallback})
    print(out / "result")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("resume-verified", "accepted-run", "reuse-cone-from", "inventory-from", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--targets", required=True)
    p.add_argument("--tier", choices=("kernel",), default="kernel")
    p.add_argument("--scope-module")
    p.add_argument("--fresh-kernel-replay", action="store_true")
    p.add_argument("--minimum-free-bytes", type=int, default=max(15_000_000_000, MIN_FREE))
    p.add_argument("--max-seconds", type=int, default=27000)
    p.add_argument("--rebuild-seconds", type=int, default=1200)
    p.add_argument("--gate-seconds", type=int, default=2700)
    p.add_argument("--max-probes-per-bucket", type=int, default=4)
    p.add_argument("--max-trials", type=int, default=32)
    p.add_argument("--max-affected-modules", type=int, default=64)
    p.add_argument("--inspect-modules", type=int, default=16)
    p.add_argument("--plan-seconds", type=int, default=1200)
    p.add_argument("--inspect-seconds", type=int, default=120)
    p.add_argument("--buckets", type=bucket_selection, default=PROBE_ORDER,
                   help="limit a resumed experiment to named buckets; instances always run last")
    args = p.parse_args(argv)
    if not 0 < args.max_seconds <= 27000 or args.minimum_free_bytes < MIN_FREE or any(
            getattr(args, k) <= 0 for k in ("rebuild_seconds", "gate_seconds", "max_probes_per_bucket", "max_trials",
                                          "max_affected_modules", "plan_seconds", "inspect_seconds")) or args.inspect_modules < 0:
        p.error(f"positive bounded budgets and at least the configured {MIN_FREE:,}-byte floor required")
    run(args)


if __name__ == "__main__":
    main()
