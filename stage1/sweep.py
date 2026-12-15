"""Opt-in full mapped-command deletion with bounded, leaves-first restoration.

Only warm verified inputs and a frozen cone are accepted. Classification does
not elaborate. A failed trial never publishes; success requires the unchanged
compiled inventory, exact target/axiom audit and fresh stock kernel replay.
"""

from collections import defaultdict
from dataclasses import asdict
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import signal
import sys
import time

from .accounting import disjoint_output
from .classify import arguments, prepare
from .core import Edit, overlay
from .runtime import MIN_FREE, BudgetExceeded, CommandFailed, Runner, atomic, sha, manifest


class SweepRunner(Runner):
    def run(self, step, argv, cwd, *, output=None):
        if step in {"build-modules", "build-closure"}:
            argv = [sys.executable, "-B", str(Path(__file__).with_name("build_capture.py")), *argv]
        return super().run(step, argv, cwd, output=output)


def edits_from(rows):
    return [Edit(r["module"], r["start"], r["end"], tuple(tuple(k) for k in r["keys"]), r["whole"])
            for r in rows]


def checkpoint_edits(previous, identity, mapping_hash, proposals):
    """Read an untrusted stopped checkpoint; its subset still needs a full gate."""
    if json.loads((previous / "identity.json").read_text()) != identity:
        raise ValueError("checkpoint baseline identity differs")
    if json.loads((previous / "mapping-reference.json").read_text())["sha256"] != mapping_hash:
        raise ValueError("checkpoint classification differs")
    if not json.loads((previous / "checkpoint.json").read_text()).get("complete"):
        raise ValueError("checkpoint owner must have stopped completely")
    saved = edits_from(json.loads((previous / "ordinary/restore.json").read_text())["accepted_build_only"])
    if not saved or len(set(saved)) != len(saved) or not set(saved) <= set(proposals):
        raise ValueError("checkpoint edits are not a nonempty exact classified subset")
    return saved


def leaves_first(index, edits):
    """Import graph order with importing leaves before their dependencies."""
    imports = {r["module"]: set(r["imports"]) for r in index}
    needed = {e.module for e in edits}
    ordered, visiting, visited = [], set(), set()
    def visit(module):
        if module in visited:
            return
        if module in visiting:
            raise ValueError("cycle in compiled module import graph")
        visiting.add(module)
        for dep in sorted(imports.get(module, ())):
            if dep in imports:
                visit(dep)
        visiting.remove(module)
        visited.add(module)
        ordered.append(module)
    for module in sorted(imports):
        visit(module)
    groups = defaultdict(list)
    for edit in sorted(edits, key=lambda e: (e.module, e.start)):
        groups[edit.module].append(edit)
    return [groups[m] for m in reversed(ordered) if m in needed]


def bisect_restore(groups, attempt, checkpoint, initial_failed=True, failure_reason=None):
    """All-at-once first, then module partitions, then individual commands.

    The accepted set is build-valid, not published. Interrupted recovery leaves
    it in checkpoint evidence only. Only the caller's final full gate publishes.
    """
    accepted, restored, pending_commands = [], {}, []
    failure_reason = failure_reason or (lambda: "failed build or unchanged inventory/gate; see last trial receipt")
    all_edits = [e for group in groups for e in group]
    if not initial_failed and attempt(all_edits):
        return all_edits, restored
    def add(batch, *, module_phase):
        trial = [e for group in batch for e in group]
        if attempt([*accepted, *trial]):
            accepted.extend(trial)
            for edit in trial:
                restored.pop(edit, None)
            checkpoint(accepted, restored)
        elif len(batch) > 1:
            mid = len(batch) // 2
            add(batch[:mid], module_phase=module_phase)
            add(batch[mid:], module_phase=module_phase)
        elif module_phase:
            why = failure_reason()
            pending_commands.append((trial, len(accepted), why))
            for edit in trial:
                restored[edit] = "module failed; command recovery pending: " + why
            checkpoint(accepted, restored)
        elif len(trial) > 1:
            mid = len(trial) // 2
            add([[e] for e in trial[:mid]], module_phase=False)
            add([[e] for e in trial[mid:]], module_phase=False)
        elif trial:
            restored[trial[0]] = failure_reason()
            checkpoint(accepted, restored)
    if len(groups) > 1:
        mid = len(groups) // 2
        add(groups[:mid], module_phase=True)
        add(groups[mid:], module_phase=True)
    elif groups:
        why = failure_reason()
        pending_commands.append((groups[0], 0, why))
        restored.update({edit: "module failed; command recovery pending: " + why for edit in groups[0]})
        checkpoint(accepted, restored)
    # Complete the coarse module pass before spending the cap on one hard file.
    # Later source commands tend to consume earlier declarations, so try their
    # deletion first. Revisit a whole failed module only if accepted context grew.
    for trial, context_size, why in pending_commands:
        trial = list(reversed(trial))
        if len(accepted) != context_size:
            add([trial], module_phase=False)
        elif len(trial) > 1:
            mid = len(trial) // 2
            add([[edit] for edit in trial[:mid]], module_phase=False)
            add([[edit] for edit in trial[mid:]], module_phase=False)
        elif trial:
            restored[trial[0]] = why
            checkpoint(accepted, restored)
    return accepted, restored


def run(args):
    from .__main__ import (allocated_bytes, check_inventory, cleanup_candidate,
                           clone_baseline, edit_state, report, target_owners, workspace_policy)
    finalizing = getattr(args, "finalize_checkpoint_from", None)
    out = disjoint_output(args.out, [args.resume_verified, args.resume_verified / "work",
                                    args.accepted_run, args.accepted_run / "result",
                                    args.reuse_cone_from, args.classification,
                                    *([finalizing] if finalizing else [])])
    if out.exists() and any(out.iterdir()):
        raise ValueError("sweep output must be empty")
    workspace_policy(out)
    (out / "evidence").mkdir(parents=True)
    runner = SweepRunner(out / "evidence", args.max_seconds, minimum_free=args.minimum_free_bytes)
    began = time.monotonic()
    def stopped(signum, frame):
        atomic(out / "received-signal.json", {"signal": signum, "at": time.time(),
               "sender": "Python handler cannot identify sender; no automatic restart"})
        runner.stop(signum, frame)
    signal.signal(signal.SIGTERM, stopped)
    ctx = prepare(args, runner)
    if ctx['accepted_plan'].get('hint_edits'):
        raise ValueError('retained hint edits require reference-prune; ordinary sweep cannot replay them')
    ctx["versions"]["sweep_build_capture_sha256"] = sha(Path(__file__).with_name("build_capture.py"))
    baseline, current, current_gate = ctx["baseline"], ctx["current"], ctx["gate"]
    sources, paths, index, adapter = ctx["sources"], ctx["paths"], ctx["index"], ctx["adapter"]
    # Read the hash-bound planning result, then recompute classification without
    # elaboration to ensure every span/family still matches retained artifacts.
    from .fastmap import classify
    with gzip.open(args.classification / "classification.json.gz", "rt") as f:
        mapping = json.load(f)
    if json.loads((args.classification / "identity.json").read_text()) != ctx["identity"]:
        raise ValueError("classification baseline identity differs")
    if not json.loads((args.classification / "sample-validation.json").read_text())["passed"]:
        raise ValueError("classification failed the independent inventory check")
    fresh = classify(index, ctx["reach"]["cone"], sources, paths, baseline, ctx["fixed"], runner)
    for field in ("edits", "instance_edits", "ilean_evidence"):
        if mapping[field] != json.loads(json.dumps(fresh[field])):
            raise ValueError("classification mapping/artifact changed: " + field)
    if mapping["fixed"] != json.loads(json.dumps([asdict(e) for e in ctx["fixed"]])):
        raise ValueError("classification accepted input differs")
    atomic(out / "identity.json", ctx["identity"])
    atomic(out / "evidence/baseline.json", ctx["trusted"])
    atomic(out / "mapping-reference.json", {"path": str(args.classification.resolve()),
           "sha256": sha(args.classification / "classification.json.gz"), "cone": ctx["cone_receipt"]})
    (out / "work").symlink_to(baseline, target_is_directory=True)
    owners = target_owners(index, ctx["targets"], ctx["config"].get("challenge_module") if ctx["config"] else None)
    fixed = list(ctx["fixed"])
    inventory_seconds = min(600, args.gate_seconds)
    reporting_seconds = min(120, max(1, args.max_seconds // 10))
    original_records = {(r["module"], tuple(d["key"])) for r in index for d in r["declarations"]}
    fixed_keys = {k for e in fixed for k in e.keys}
    def new_record_count(es):
        keys = {k for e in es for k in e.keys} - fixed_keys
        return sum(k in keys for m, k in original_records)
    selected, restored = list(fixed), {}
    rebuilds, results, history = 0, {}, []
    fallback = None
    phases = [] if args.instances_only else [("ordinary", edits_from(mapping["edits"]))]
    if finalizing:
        if args.instances:
            raise ValueError("checkpoint finalization cannot start an instance search")
        saved = checkpoint_edits(finalizing, ctx["identity"], sha(args.classification / "classification.json.gz"),
                                 phases[0][1])
        atomic(out / "checkpoint-finalization.json", {
            "source_run": str(finalizing.resolve()), "commands": len(saved),
            "source_restore_sha256": sha(finalizing / "ordinary/restore.json"),
            "mode": "fresh rebuild, exact inventory and full kernel gate; no search acceptance reused"})
        phases = [("ordinary", saved)]
    if args.instances or args.instances_only:
        phases.append(("instances", edits_from(mapping["instance_edits"])))
    for phase, proposals in phases:
        stats = {"proposed_commands": len(proposals), "proposed_records": new_record_count(proposals)}
        results[phase] = stats
        if not proposals:
            stats["status"] = "no eligible command"
            continue
        trial_out = out / phase
        (trial_out / "evidence").mkdir(parents=True)
        candidate = trial_out / "candidate"
        gate = None
        last_failure = None
        accepted = []
        rejected = {}
        try:
            runner.check(out)
            if time.monotonic() + args.rebuild_seconds + args.gate_seconds + inventory_seconds + reporting_seconds >= runner.deadline:
                raise BudgetExceeded("not enough reserved time for rebuild and full gate")
            before = shutil.disk_usage(out).free
            with runner.phase("warm built candidate clone", 600):
                clone = clone_baseline(current, candidate, runner, current / ctx["packages_dir"], isolate_shared=True)
            atomic(trial_out / "clone.json", {"receipt": clone, "free_before": before,
                   "free_after": shutil.disk_usage(out).free, "allocated_bytes": allocated_bytes(candidate)})
            candidate_modules = {r["module"]: candidate / paths[r["module"]].relative_to(baseline) for r in index}

            def attempt(extra, *, verify=False, final=False):
                nonlocal rebuilds, gate, last_failure
                # Reserve one last combined rebuild/replay before accepting
                # another diagnostic trial. Never publish build-only subsets.
                limit = args.max_rebuilds if final else args.max_rebuilds - 1
                if rebuilds >= limit:
                    raise BudgetExceeded("rebuild count cap; final gate reserved")
                reserve = 0 if final else args.gate_seconds + args.final_rebuild_seconds + inventory_seconds + reporting_seconds
                if time.monotonic() + reserve + 10 >= runner.deadline:
                    raise BudgetExceeded("reserved final rebuild/kernel gate time reached")
                rebuilds += 1
                active = [*selected, *extra]
                from .generated_inventory import exact_plan, exact_check
                body_expected = exact_plan(index, active, mapping=mapping) if verify else None
                if verify:
                    atomic(out / "evidence" / f"body-inventory-{rebuilds:04d}-expected.json", body_expected)
                runner.check(out)
                checkpoint = {"phase": phase, "rebuild": rebuilds, "verified": False,
                              "active_edits": [asdict(e) for e in active], "complete": False,
                              "last_verified_result": str(current)}
                atomic(out / "checkpoint.json", checkpoint)
                edit_state(candidate, candidate_modules, sources, active, trial_out / "held")
                row = {"number": rebuilds, "phase": phase, "commands": len(extra),
                       "records": new_record_count(extra), "verify": verify,
                       "started_at": time.time(), "edits": [asdict(e) for e in extra]}
                started = time.monotonic()
                try:
                    # A diagnostic cannot spend the reserved final publication
                    # time even if its own rebuild limit is much larger.
                    available = runner.deadline - time.monotonic() - reserve
                    with runner.phase("sweep trial preserving final publication time", max(0, available)):
                        seconds = args.final_rebuild_seconds if final else args.rebuild_seconds
                        with runner.phase("sweep candidate rebuild", seconds):
                            builds = adapter.build(candidate, candidate_modules)
                        row["build_passed"] = True
                        with runner.phase("exact compiled inventory", inventory_seconds):
                            actual_index = adapter.index(candidate, candidate_modules)
                            try:
                                check_inventory(index, actual_index, active)
                            except ValueError:
                                gone = {k for e in active for k in e.keys}
                                expected = {r["module"]: {(tuple(d["key"]), d.get("canonical_module",r["module"]))
                                            for d in r["declarations"] if tuple(d["key"]) not in gone} for r in index}
                                actual = {r["module"]: {(tuple(d["key"]), d.get("canonical_module",r["module"]))
                                          for d in r["declarations"]} for r in actual_index}
                                diff = {m: {"missing": sorted(expected.get(m,set())-actual.get(m,set()),key=repr),
                                            "extra": sorted(actual.get(m,set())-expected.get(m,set()),key=repr)}
                                        for m in expected.keys() | actual.keys() if expected.get(m) != actual.get(m)}
                                atomic(out / "evidence" / f"inventory-diff-{rebuilds:04d}.json", diff)
                                raise
                        row["inventory_passed"] = True
                        body_inventory = exact_check(index, actual_index, active, body_expected) if verify else None
                        if verify:
                            with runner.phase("unchanged complete kernel gate", args.gate_seconds):
                                gate = adapter.gate(candidate, candidate_modules, owners, ctx["versions"],
                                                    baseline=ctx["trusted"], builds=builds, inventory_audit=body_inventory)
                                gate = adapter.compare(candidate, baseline, owners, ctx["trusted"], gate)
                                if gate.get("comparator", {}).get("status") == "failed":
                                    raise ValueError("Comparator rejected sweep")
                            atomic(out / "evidence" / f"gate-{rebuilds:04d}.json", gate)
                    row.update(passed=True, full_gate=verify)
                    return True
                except (BudgetExceeded, CommandFailed, ValueError) as exc:
                    row.update(passed=False, reason=str(exc))
                    last_failure = f"trial {rebuilds:04d}: {exc}"
                    if isinstance(exc, CommandFailed):
                        row["failure_receipt"] = exc.receipt
                        log = out / "evidence" / exc.receipt["log"]
                        last_failure += "; log " + str(log)
                        text = log.read_text(errors="replace")
                        errors = [line for line in text.splitlines() if "error:" in line.lower()]
                        row["failure_excerpt"] = "\n".join(errors[:20])[:6000] or text[-3000:]
                        if exc.receipt["exit_code"] < 0:
                            # An unrequested signal is not a deletion culprit.
                            # Do not retry/restart it through automatic bisection.
                            runner.stop()
                            raise BudgetExceeded("child terminated by signal; no automatic restart: " + last_failure)
                    runner.check(out)
                    return False
                finally:
                    row.update(wall_seconds=time.monotonic() - started, free_after=shutil.disk_usage(out).free)
                    history.append(row)
                    atomic(out / "evidence" / f"trial-{rebuilds:04d}.json", row)
                    atomic(out / "trial-summary.json", [{k: v for k, v in r.items() if k != "edits"} for r in history])

            def checkpoint(accepted_build_only, rejected_build):
                atomic(trial_out / "restore.json", {"accepted_build_only": [asdict(e) for e in accepted_build_only],
                       "restored": [{**asdict(e), "reason": why} for e, why in rejected_build.items()]})

            # The first candidate really deletes every eligible command at
            # once, with the same complete kernel gate if the build succeeds.
            if attempt(proposals, verify=True, final=bool(finalizing)):
                accepted = proposals
            elif finalizing:
                rejected.update({e: "checkpoint failed its fresh combined build/inventory/kernel gate" for e in proposals})
            else:
                gate_sensitive = bool(history and history[-1].get("inventory_passed"))
                recovery_attempt = (lambda es: attempt(es, verify=True)) if gate_sensitive else attempt
                try:
                    accepted, rejected = bisect_restore(leaves_first(index, proposals), recovery_attempt, checkpoint,
                                                        failure_reason=lambda: last_failure or "initial full trial failed")
                except BudgetExceeded as exc:
                    saved = trial_out / "restore.json"
                    if saved.exists():
                        snap = json.loads(saved.read_text())
                        accepted = edits_from(snap["accepted_build_only"])
                        rejected = {e: r["reason"] for r in snap["restored"] for e in edits_from([r])}
                    stats["recovery_stop"] = str(exc)
                if accepted and not runner.interrupted:
                    if not attempt(accepted, verify=True, final=True):
                        # An exhausted cap or final gate failure withdraws the
                        # unverified subset. Previous verified source is intact.
                        rejected.update({e: "final combined kernel/inventory gate failed" for e in accepted})
                        accepted = []
                else:
                    accepted = []
            if accepted:
                selected.extend(accepted)
                current, current_gate = candidate, gate
                stats.update(status="passed unchanged full kernel gate", accepted_commands=len(accepted),
                             accepted_records=new_record_count(accepted))
            else:
                stats.update(status="no newly verified publication", accepted_commands=0, accepted_records=0)
            for e in proposals:
                if e not in accepted and e not in rejected:
                    rejected[e] = "restored/withdrawn by rebuild or wall bound; not proved individually necessary"
            restored.update(rejected)
        except (BudgetExceeded, CommandFailed, ValueError, OSError) as exc:
            stats.update(status="stopped; last verified result retained", reason=str(exc),
                         accepted_commands=0, accepted_records=0)
            restored.update({e: str(exc) for e in proposals})
            fallback = str(exc)
        finally:
            stats.update(rebuilds_total=rebuilds, wall_seconds=time.monotonic() - began,
                         peak_rss_bytes=runner.peak * 1024, minimum_free_bytes=runner.minimum_free_bytes,
                         free_after=shutil.disk_usage(out).free)
            atomic(out / "sweep-results.json", {"phases": results, "rebuilds": rebuilds,
                   "last_verified_result": str(current)})
            if candidate.exists() and candidate != current:
                cleanup_candidate(candidate, trial_out, baseline)
    (out / "result").symlink_to(current, target_is_directory=True)
    if current == ctx["current"]:
        # A no-new-cut fallback reuses its prior proof evidence explicitly;
        # relative export paths must not point to this empty evidence directory.
        current_gate = json.loads(json.dumps(current_gate))
        for reference in current_gate.get("solution_exports", {}).values():
            original = (args.accepted_run / "evidence" / reference["path"]).resolve()
            if sha(original) != reference["sha256"]:
                raise ValueError("retained fallback export changed before publication")
            reference["path"] = str(original)
        current_gate["retained_gate_reference"] = {"path": str((args.accepted_run / "gate.json").resolve()),
                                                   "sha256": sha(args.accepted_run / "gate.json")}
        current_gate.setdefault("comparator", {"status": "not run",
                               "reason": "unchanged retained kernel gate; no new cut published"})
    atomic(out / "plan.json", {"edits": [asdict(e) for e in selected], "retention": {},
           "compiled_family_coverage": "global-key"})
    report(out, ctx["package"], index, sources, selected, restored, {},
           {**current_gate, "wall_seconds": time.monotonic() - began,
            "peak_rss_bytes": runner.peak * 1024, "minimum_free_bytes": runner.minimum_free_bytes,
            "sweep": results}, fallback, [], closure={r["module"] for r in index}, source_paths=paths,
           global_families=True)
    atomic(out / "checkpoint.json", {"phase": "done", "complete": True, "baseline_passed": True,
           "result": str(current), "rebuilds": rebuilds, "fallback": fallback})
    atomic(out / "sweep-results.json", {"phases": results, "rebuilds": rebuilds,
           "last_verified_result": str(current), "new_records": new_record_count(selected),
           "wall_seconds": time.monotonic() - began, "peak_rss_bytes": runner.peak * 1024,
           "minimum_free_bytes": runner.minimum_free_bytes, "free_after": shutil.disk_usage(out).free})
    print(str(out / "result"))
    if runner.interrupted:
        # The verified fallback is durable, but a signal must stop a serial
        # controller rather than looking like permission to launch another job.
        raise SystemExit(2)


def main(argv=None):
    p = arguments(__doc__)
    p.set_defaults(max_seconds=12600)
    p.add_argument("--classification", type=Path, required=True)
    p.add_argument("--max-rebuilds", type=int, default=128)
    p.add_argument("--rebuild-seconds", type=int, default=1800)
    p.add_argument("--final-rebuild-seconds", type=int, default=1800)
    p.add_argument("--gate-seconds", type=int, default=2700)
    p.add_argument("--instances", action="store_true")
    p.add_argument("--instances-only", action="store_true",
                   help="only probe instances from the current verified input; skip ordinary search")
    p.add_argument("--finalize-checkpoint-from", type=Path,
                   help="only rebuild and fully gate a stopped run's classified build-only subset")
    args = p.parse_args(argv)
    if args.instances_only and (args.instances or args.finalize_checkpoint_from):
        p.error("--instances-only cannot be combined with --instances or checkpoint finalization")
    if args.minimum_free_bytes < MIN_FREE or not 0 < args.max_seconds <= 27000 or any(
            getattr(args, name) <= 0 for name in ("max_rebuilds", "rebuild_seconds", "gate_seconds", "final_rebuild_seconds")):
        p.error("positive bounded budgets and at least the configured free-space floor required")
    run(args)


if __name__ == "__main__":
    main()
