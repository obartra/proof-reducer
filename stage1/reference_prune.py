"""Opt-in reference-aware pruning, A first then atomic B hint/declaration trials."""

from collections import Counter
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
from .core import metrics
from .references import graph, transform, closed_removals
from .runtime import (
    MIN_FREE,
    BudgetExceeded,
    CommandFailed,
    atomic,
    manifest,
    sha,
    tree_sha,
)
from .sweep import SweepRunner, bisect_restore, edits_from, leaves_first


class ReferenceRunner(SweepRunner):
    export_seeds = None

    def run(self, step, argv, cwd, *, output=None):
        if step == "kernel-export" and output is not None and self.export_seeds:
            position = next(i for i, v in enumerate(argv) if v == "leanexport")
            seed = self.export_seeds[argv[position + 1]]
            helper = Path(__file__).with_name("export_capture.py")
            receipt = super().run(
                step,
                [
                    sys.executable,
                    "-B",
                    str(helper),
                    seed["path"],
                    str(output),
                    seed["sha256"],
                    *argv,
                ],
                cwd,
            )
            capture = Path(str(output) + ".capture.json")
            row = json.loads(capture.read_text())
            if (
                not row["complete"]
                or row["exporter_argv"] != list(argv)
                or row["fresh_stdout_sha256"] != sha(output)
            ):
                raise ValueError("fresh exporter stdout binding failed")
            return {
                **receipt,
                "fresh_export_capture": dict(
                    path=str(capture), sha256=sha(capture), helper_sha256=sha(helper)
                ),
            }
        return super().run(step, argv, cwd, output=output)


def validate_working_candidate(candidate, ctx, expected, reference_sha256):
    """A stopped private cache is never a baseline or proof certificate."""
    candidate = candidate.absolute()
    if (
        candidate.name != "candidate"
        or candidate.parent.name != "A"
        or candidate.is_symlink()
    ):
        raise ValueError("warm workspace must be a private Stage 1 A/candidate")
    old = candidate.parent.parent
    if (candidate.parent / "published-workspace.json").exists():
        raise ValueError("cannot mutate a previously published workspace")
    checkpoint = json.loads((old / "checkpoint.json").read_text())
    identity = json.loads((old / "identity.json").read_text())
    reference = json.loads((old / "reference-input.json").read_text())
    if (
        not checkpoint.get("complete")
        or identity != ctx["identity"]
        or reference["sha256"] != reference_sha256
    ):
        raise ValueError("warm workspace has no matching stopped reference run")
    for protected in (ctx["baseline"], ctx["current"], (old / "result").resolve()):
        a, b = candidate.resolve(), protected.resolve()
        if a.is_relative_to(b) or b.is_relative_to(a):
            raise ValueError("cannot mutate a baseline or published workspace")
    if manifest(candidate) != expected:
        raise ValueError("warm source differs from exact all-A candidate plan")
    return dict(
        candidate=str(candidate),
        stopped_run=str(old),
        checkpoint_sha256=sha(old / "checkpoint.json"),
        reference_sha256=reference_sha256,
        source_tree_sha256=tree_sha(expected),
        proof_trust="none; complete rebuild/inventory/fresh kernel gate required",
    )


def inventory_partition(edits, difference):
    implicated = {
        m for m, row in difference.items() if row.get("missing") or row.get("extra")
    }
    retained = [e for e in edits if e.module in implicated]
    retry = [e for e in edits if e.module not in implicated]
    return (retry, retained) if retry and retained else None



def prior_inventory_rejection(history, batch):
    """A known exact failed selection need not be rebuilt during bisection.

    This is rejection-only. A time/signal/build failure is not an inventory
    finding; a previous pass never exempts a new selection from the full gate.
    """
    wanted = frozenset(batch)
    for row in history:
        if (row.get("build_passed") and not row.get("passed")
                and row.get("inventory_difference") and not row.get("inventory_passed")
                and frozenset(edits_from(row["edits"])) == wanted):
            return row
    return None


def run(args):
    from .__main__ import (
        check_inventory,
        cleanup_candidate,
        clone_baseline,
        report,
        target_owners,
    )

    out = disjoint_output(
        args.out,
        [
            args.resume_verified,
            args.resume_verified / "work",
            args.accepted_run,
            args.accepted_run / "result",
            args.reuse_cone_from,
            args.references,
            *([args.proposal_ids] if getattr(args, "proposal_ids", None) else []),
            *([args.restore_inventory_from] if getattr(args, "restore_inventory_from", None) else []),
            *([args.space_fallback_from] if getattr(args, "space_fallback_from", None) else []),
            *([args.working_candidate] if args.working_candidate else []),
        ],
    )
    if out.exists() and any(out.iterdir()):
        raise ValueError("reference candidate output must be empty")
    (out / "evidence").mkdir(parents=True)
    runner = ReferenceRunner(
        out / "evidence", args.max_seconds, minimum_free=args.minimum_free_bytes
    )
    began = time.monotonic()
    overall_deadline = runner.deadline
    if args.build_growth_bytes is not None:
        runner.space_estimates["build"] = args.build_growth_bytes

    def stopped(signum, frame):
        atomic(
            out / "received-signal.json",
            dict(signal=signum, at=time.time(), sender="unknown; no automatic restart"),
        )
        runner.stop()

    signal.signal(signal.SIGTERM, stopped)
    ctx = prepare(args, runner)
    baseline, current, current_gate = ctx["baseline"], ctx["current"], ctx["gate"]
    sources, paths, index, adapter = (
        ctx["sources"],
        ctx["paths"],
        ctx["index"],
        ctx["adapter"],
    )
    adapter.comparator_reason = (
        "opt-in reference-aware pruning at the retained kernel tier"
    )
    ctx["versions"]["reference_transform_sha256"] = sha(
        Path(__file__).with_name("references.py")
    )
    ctx["versions"]["reference_syntax_helper_sha256"] = sha(
        Path(__file__).with_name("ReferenceSyntax.lean")
    )
    ctx["versions"]["reference_resource_helper_sha256"] = sha(
        Path(__file__).with_name("reference_resources.py")
    )
    ctx["versions"]["reference_batch_helper_sha256"] = sha(
        Path(__file__).with_name("reference_batches.py")
    )
    with gzip.open(args.references / "references.json.gz", "rt") as f:
        ref = json.load(f)
    if json.loads((args.references / "identity.json").read_text()) != ctx["identity"]:
        raise ValueError("reference baseline differs")
    classification = Path(ref["inputs"]["original_classification"])
    if (
        sha(classification / "classification.json.gz")
        != ref["inputs"]["original_sha256"]
    ):
        raise ValueError("original classification changed")
    with gzip.open(classification / "classification.json.gz", "rt") as f:
        mapping = json.load(f)
    from .reference_batches import frozen_input

    graph_fixed = frozen_input(ref, args.accepted_run, mapping,
                               getattr(args, "finish_class_a", False))
    prior_plan = ctx["accepted_plan"]
    if (
        prior_plan.get("hint_edits")
        and prior_plan.get("original_classification_sha256")
        != ref["inputs"]["original_sha256"]
    ):
        raise ValueError(
            "retained reference cuts use a different original command mapping"
        )
    barriers = ref.get("compiled_environment_barriers", [])
    for b in barriers:
        for name in ("failed_trial", "passing_control", "inventory_diff"):
            if sha(Path(b[name])) != b[name + "_sha256"]:
                raise ValueError("changed generated-realization evidence")
    inventory_groups = ref.get("inventory_groups", [])
    for group in inventory_groups:
        for name in ("failed_trial", "inventory_diff"):
            if sha(Path(group[name])) != group[name + "_sha256"]:
                raise ValueError("changed unresolved inventory-group evidence")
    from .reference_syntax import load_syntax

    syntax = load_syntax(ref["syntax_evidence"], ctx, mapping)
    fresh = graph(
        mapping,
        sources,
        paths,
        baseline,
        graph_fixed,
        runner,
        barriers=barriers,
        imports={r["module"]: r["imports"] for r in index},
        syntax=syntax,
        generation_guard=ref.get("generation_guard", False),
        inventory_groups=inventory_groups,
        detailed_positions=ref.get("detailed_positions", False),
    )
    for field in ("classes", "commands", "references", "hints", "ilean_evidence"):
        if fresh[field] != ref[field]:
            raise ValueError("reference graph changed: " + field)
    if ref["metadata_errors"]:
        raise ValueError("incomplete reference metadata; no deletion")
    relaxation = None
    relaxation_ids = None
    if getattr(args, "relax_generated_family", False):
        from .reference_relax import relax
        proposal_binding = None
        allowed_ids = None
        if getattr(args, "proposal_ids", None):
            raw = args.proposal_ids.read_bytes()
            selection = json.loads(raw)
            if (not isinstance(selection, dict) or selection.get("schema") != 1
                    or selection.get("frozen_reference_sha256") != sha(args.references / "references.json.gz")):
                raise ValueError("proposal selection must bind this exact frozen reference graph")
            allowed_ids = selection.get("command_ids")
            if not isinstance(allowed_ids, list):
                raise ValueError("proposal selection needs a command_ids list")
            proposal_binding = dict(path=str(args.proposal_ids.resolve()),
                                   sha256=hashlib.sha256(raw).hexdigest())
        ref, relaxation_ids, relaxation = relax(
            ref, mapping, ctx["fixed"],
            retry_retained_a=getattr(args, "retry_retained_a", False),
            allowed_ids=allowed_ids, retry_lexical=getattr(args, "retry_lexical", False),
            all_relaxed_a=getattr(args, "all_relaxed_a", False))
        if proposal_binding:
            relaxation["proposal_selection_input"] = proposal_binding
        relaxation.update(frozen_reference_sha256=sha(args.references / "references.json.gz"),
                          original_classification_sha256=ref["inputs"]["original_sha256"],
                          accepted_plan_sha256=sha(args.accepted_run / "plan.json"),
                          helper_sha256=sha(Path(__file__).with_name("reference_relax.py")))
        runner.admit("export-generated-relaxation", out, 512 * 1024**2,
                     basis="bounded compressed generated-edge ledger and classification report")
        with gzip.open(out / "generated-relaxation.json.gz", "wt") as stream:
            json.dump(relaxation, stream, sort_keys=True)
        atomic(out / "generated-relaxation-summary.json",
               {k: v for k, v in relaxation.items() if k != "dropped_edges"})
        if getattr(args, "classify_only", False):
            atomic(out / "checkpoint.json", dict(complete=True, classification_only=True))
            print(json.dumps({k: v for k, v in relaxation.items()
                              if k not in {"dropped_edges", "proposed_command_ids", "kept_cohort_anchor_ids"}}))
            return
    atomic(out / "identity.json", ctx["identity"])
    atomic(out / "evidence/baseline.json", ctx["trusted"])
    atomic(
        out / "reference-input.json",
        dict(
            path=str(args.references.resolve()),
            sha256=sha(args.references / "references.json.gz"),
        ),
    )
    (out / "work").symlink_to(baseline, target_is_directory=True)
    owners = target_owners(
        index,
        ctx["targets"],
        ctx["config"].get("challenge_module") if ctx["config"] else None,
    )
    initial_ids = set(prior_plan.get("reference_removed_command_ids", []))
    selected = list(ctx["fixed"])
    selected_ids = set(initial_ids)
    audit_generated = getattr(args, "audit_generated_inventory", False)
    expected_mode = getattr(args, "expected_generated_inventory", False) or audit_generated
    if prior_plan.get("compiled_family_coverage") in {"expected-generated-v1", "source-exact-generated-audit-v1"} and not expected_mode:
        raise ValueError("retained expected-generated results require --expected-generated-inventory")
    if prior_plan.get("compiled_family_coverage") == "source-exact-generated-audit-v1" and not audit_generated:
        raise ValueError("retained generated-audit results require --audit-generated-inventory")
    inventory_states = {}
    if expected_mode:
        from .expected_inventory import prepare as expected_inventory, check as check_expected, digest, load_publication
        if audit_generated:
            from .generated_inventory import prepare as prepare_generated, check as check_expected
            dependency_artifacts = None
            if getattr(args, 'generated_dependency_artifacts', None):
                dependency_artifacts = json.loads(args.generated_dependency_artifacts.read_text())
            def expected_inventory(index, active, mapping):
                return prepare_generated(index, active, mapping,
                                         dependency_artifacts=dependency_artifacts)

        def persist_inventory(label, active, expected, actual, *, origin):
            runner.admit("export-expected-generated-inventory", out, 64 * 1024**2,
                         basis="bounded frozen allowance, compiled inventory and check receipt")
            expected_path = out / "evidence" / (label + "-expected.json")
            if expected_path.exists():
                if json.loads(expected_path.read_text()) != expected:
                    raise ValueError("pre-build generated allowance changed")
            else:
                atomic(expected_path, expected)
            actual_path = out / "evidence" / (label + "-actual.json.gz")
            with gzip.open(actual_path, "wt") as stream:
                json.dump(actual, stream, sort_keys=True)
            check_path = out / "evidence" / (label + "-check.json")
            atomic(check_path, check_expected(index, actual, active, expected))
            binding = dict(mapping_path=str((classification / "classification.json.gz").resolve()),
                           origin=origin, **{kind: dict(path=p.name, sha256=sha(p)) for kind, p in
                                           (("expected", expected_path), ("actual", actual_path), ("check", check_path))})
            inventory_states[digest([asdict(e) for e in active])] = (actual, binding)
            return binding

        if prior_plan.get("compiled_family_coverage") in {"expected-generated-v1", "source-exact-generated-audit-v1"}:
            initial_inventory = load_publication(args.accepted_run, index, selected, prior_plan)
        else:
            gone = {key for e in selected for key in e.keys}
            whole = {e.module for e in selected if e.whole}
            initial_inventory = [{**r, "declarations": [d for d in r["declarations"] if tuple(d["key"]) not in gone]}
                                 for r in index if r["module"] not in whole]
        persist_inventory("retained-inventory", selected, expected_inventory(index, selected, mapping),
                          initial_inventory, origin="retained completed gate and exact accepted inventory; no new baseline build")
    restored = {}
    history = []
    phases = {}
    rebuilds = 0
    all_commands = {c["id"]: c for c in mapping["commands"]}
    absent_ids = {r["command_id"] for r in ref["commands"] if r["already_removed"]}
    fixed_by_module = {}
    for edit in selected:
        fixed_by_module.setdefault(edit.module, []).append(edit)
    absent_ids.update(c["id"] for c in mapping["commands"] if any(
        e.start <= c["start"] and c["end"] <= e.end
        for e in fixed_by_module.get(c["module"], [])
    ))
    command_rows = {r["command_id"]: r for r in ref["commands"]}
    spans = {
        (r["module"], r["start"], r["end"]): r["command_id"] for r in ref["commands"]
    }
    proposals = edits_from(mapping["edits"])
    command_ids = {e: spans[e.module, e.start, e.end] for e in proposals}
    eligible = {r["command_id"] for r in ref["commands"] if not r["already_removed"]}
    if relaxation_ids is not None:
        eligible &= relaxation_ids
    # Export budgets are based on the measured retained proof, with 25% room.
    exports = ctx["trusted"].get("solution_exports", {})
    if exports:
        sizes = [
            (args.resume_verified / "evidence" / r["path"]).stat().st_size
            for r in exports.values()
        ]
        runner.space_estimates["export"] = max(sizes) * 5 // 4 + 64 * 1024 * 1024
        if args.clone_identical_exports:
            runner.export_seeds = exports
            ctx["versions"]["export_capture_sha256"] = sha(
                Path(__file__).with_name("export_capture.py")
            )
    phase_gates = {}
    inventory_seconds = args.inventory_seconds or min(600, args.gate_seconds)
    reporting_seconds = min(120, max(1, args.max_seconds // 10))

    def rendered(active, ids, *, supervise=False):
        output, provenance = {}, []
        for module, raw in sources.items():
            if supervise:
                runner.check(out)
            value, changes = transform(raw, module, active, ids, ref)
            for h in changes:
                h["file"] = paths[module].relative_to(baseline).as_posix()
                h["command_start"] = all_commands[h["command_id"]]["start"]
                h["command_end"] = all_commands[h["command_id"]]["end"]
            output[module] = value
            provenance.extend(changes)
        return output, provenance

    def totals(active, ids):
        values, _ = rendered(active, ids)
        result = Counter()
        seen = set()
        for m, value in values.items():
            path = str(paths[m])
            if path not in seen:
                result.update(metrics(value))
                seen.add(path)
        keys = {k for e in active for k in e.keys}
        result["declarations"] = sum(
            tuple(d["key"]) not in keys for r in index for d in r["declarations"]
        )
        if expected_mode and digest([asdict(e) for e in active]) in inventory_states:
            actual, _ = inventory_states[digest([asdict(e) for e in active])]
            result["declarations"] = sum(len(r["declarations"]) for r in actual)
        return dict(result)

    initial = totals(selected, selected_ids)
    working_candidate = None
    phase_reuse_blocked = False
    for phase in ("A", "B"):
        if phase == "B" and args.hint_build_growth_bytes is not None:
            runner.space_estimates["build"] = args.hint_build_growth_bytes
        # A failed isolation search must not spend B's independent trial budget.
        runner.deadline = (
            min(
                overall_deadline,
                began + (args.class_a_seconds or args.max_seconds * 0.6),
            )
            if phase == "A" and not args.only_class
            else overall_deadline
        )
        if phase == "B" and args.hint_seconds:
            runner.deadline = min(runner.deadline, time.monotonic() + args.hint_seconds)
        if args.only_class and phase != args.only_class:
            continue
        extra = [
            e
            for e in proposals
            if command_ids[e] in eligible
            and command_ids[e] not in absent_ids
            and command_rows[command_ids[e]]["classification"] == phase
        ]
        phase_out = out / phase
        (phase_out / "evidence").mkdir(parents=True)
        candidate = (
            args.working_candidate
            if phase == "A" and args.working_candidate
            else working_candidate
            if phase == "B" and args.reuse_phase_workspace and working_candidate
            else phase_out / "candidate"
        )
        gate = None
        failure = None
        accepted = []
        rejected = {}
        verified_selection = None
        verified_workspace = None
        verified_batch = []
        verified_gate = None
        before = totals(selected, selected_ids)
        stats = dict(proposed_commands=len(extra), before=before)
        phases[phase] = stats
        if not extra:
            stats.update(
                status="no live commands in class", accepted_commands=0, after=before
            )
            continue
        try:
            if phase == "A" and getattr(args, "space_fallback_from", None):
                from .reference_resources import bounded_prefix, validate_refusal

                refusal = validate_refusal(
                    args.space_fallback_from, ctx["identity"],
                    sha(args.references / "references.json.gz"), prior_plan, len(extra),
                )
                whole = extra
                extra, selection = bounded_prefix(
                    index, whole, command_ids, ref["references"], baseline, paths,
                    args.build_growth_bytes, args.fallback_module_limit,
                    args.fallback_affected_module_limit, runner,
                )
                stats["resource_fallback"] = dict(refusal=refusal, **selection)
                stats["attemptable_commands"] = len(extra)
                runner.admit("export-space-fallback-plan", out, 2 * 1024**2,
                             basis="bounded selection and refusal receipt")
                atomic(out / "space-fallback-selection.json", stats["resource_fallback"])
                restored.update({e: "withdrawn by source-closed prospective resource prefix; necessity unproved"
                                 for e in whole if e not in extra})
                if not extra:
                    raise BudgetExceeded("no dependency-closed A prefix fits the prospective growth allowance")
            if phase == "B":
                from .reference_resources import nonhint_survivors

                blocked = nonhint_survivors(ref["references"],
                                           {command_ids[e] for e in extra},
                                           selected_ids | absent_ids)
                stats["surviving_nonhint_retention"] = blocked
                restored.update({e: "kept: non-hint reference from an actual surviving command after A restoration/resource fallback"
                                 for e in extra if command_ids[e] in blocked})
                extra = [e for e in extra if command_ids[e] not in blocked]
                stats["attemptable_commands"] = len(extra)
                if not extra:
                    raise BudgetExceeded("no B commands remain after actual surviving-reference guard")
            if phase == "B" and phase_reuse_blocked:
                raise BudgetExceeded(
                    "immutable A checkpoint could not fit; preserving live verified workspace"
                )
            if (
                time.monotonic()
                + (args.final_rebuild_seconds if phase == "A" else 10)
                + args.gate_seconds
                + inventory_seconds
                + reporting_seconds
                >= runner.deadline
            ):
                raise BudgetExceeded("reserved final build and full gate do not fit")
            if phase == "A" and args.working_candidate:
                values, _ = rendered(
                    [*selected, *extra], selected_ids | {command_ids[e] for e in extra}
                )
                expected = dict(ctx["identity"]["files"])
                expected.update(
                    {
                        paths[m].relative_to(baseline).as_posix(): hashlib.sha256(
                            v
                        ).hexdigest()
                        for m, v in values.items()
                    }
                )
                clone = validate_working_candidate(
                    candidate,
                    ctx,
                    expected,
                    sha(args.references / "references.json.gz"),
                )
                runner.admit(
                    "reuse-stopped-private-workspace",
                    out,
                    0,
                    basis="no copy; exact source checked, unverified artifacts only",
                )
            elif phase == "B" and candidate == working_candidate:
                if manifest(candidate) != manifest(current):
                    raise ValueError(
                        "private workspace differs from immutable A checkpoint"
                    )
                runner.admit(
                    "reuse-private-phase-workspace",
                    out,
                    0,
                    basis="no copy or path change; immutable verified input kept",
                )
                clone = dict(
                    reused_private_workspace=str(candidate),
                    immutable_input=str(current),
                )
            else:
                with runner.phase("warm verified clone", 600):
                    clone = clone_baseline(
                        current,
                        candidate,
                        runner,
                        current / ctx["packages_dir"],
                        isolate_shared=True,
                    )
            if phase == "A":
                working_candidate = candidate
            atomic(
                phase_out / "clone.json",
                dict(receipt=clone, free_after=shutil.disk_usage(out).free),
            )
            candidate_modules = {
                m: candidate / p.relative_to(baseline)
                for m, p in paths.items()
                if m in sources
            }
            warm_setup = None
            if phase == 'A' and args.working_candidate and args.finish_class_a:
                from .reference_batches import setup_snapshot
                runner.admit('export-warm-setup-state', out, 1024**2,
                             basis='hash ledger only; existing setup state is preserved')
                warm_setup = setup_snapshot(candidate, candidate_modules)
                atomic(phase_out / 'warm-setup-state.json', warm_setup)

            def attempt(batch, *, verify=False, final=False, initial=False):
                nonlocal \
                    rebuilds, \
                    gate, \
                    failure, \
                    verified_selection, \
                    verified_workspace, \
                    verified_batch, \
                    verified_gate
                if phase == "A":
                    requested = {command_ids[e] for e in batch}
                    closed = closed_removals(
                        requested, {command_ids[e] for e in extra}, ref["references"],
                        absent_ids | selected_ids,
                    )
                    if closed != requested:
                        failure = "known source dependency of a restored A caller; no rebuild needed"
                        atomic(
                            out
                            / "evidence"
                            / f"source-rejection-{time.time_ns()}.json",
                            dict(
                                proposed=[asdict(e) for e in batch],
                                must_restore=[
                                    asdict(e)
                                    for e in batch
                                    if command_ids[e] not in closed
                                ],
                                reason=failure,
                            ),
                        )
                        return False
                if phase == "A" and getattr(args, "finish_class_a", False) and not verify:
                    known = prior_inventory_rejection(history, batch)
                    if known is not None:
                        failure = "previous exact selection failed unchanged inventory in trial %04d" % known["number"]
                        atomic(out / "evidence" / f"cached-inventory-rejection-{time.time_ns()}.json",
                               dict(source_trial=known["number"], inventory_difference=known["inventory_difference"],
                                    edits=[asdict(e) for e in batch], reason=failure,
                                    new_rebuild=False, acceptance=False))
                        return False
                reserve = (
                    0
                    if final or initial or phase == "B"
                    else args.final_rebuild_seconds
                    + args.gate_seconds
                    + inventory_seconds
                    + reporting_seconds
                )
                if rebuilds >= args.max_rebuilds - (0 if final or phase == "B" else 1):
                    raise BudgetExceeded("rebuild cap; final gate reserved")
                if time.monotonic() + reserve + 10 >= runner.deadline:
                    raise BudgetExceeded("final gate reserve reached")
                runner.check(out)
                if phase == "B" and verified_workspace == candidate:
                    raise BudgetExceeded(
                        "publishing last kernel-verified batch; immutable checkpoint copy could not fit"
                    )
                active = [*selected, *batch]
                ids = selected_ids | {command_ids[e] for e in batch}
                verified_selection = None
                values, hints = rendered(active, ids, supervise=True)
                rebuilds += 1
                started = time.monotonic()
                row = dict(
                    number=rebuilds,
                    phase=phase,
                    commands=len(batch),
                    edits=[asdict(e) for e in batch],
                    hints=hints,
                    started_at=time.time(),
                    verify=verify,
                    initial_full_gate=initial,
                )
                if warm_setup is not None:
                    row['warm_setup_state_sha256'] = tree_sha(warm_setup)
                expected = None
                if expected_mode:
                    expected = expected_inventory(index, active, mapping)
                    expected_path = out / "evidence" / f"inventory-{rebuilds:04d}-expected.json"
                    runner.admit("export-pre-build-generated-allowance", out, 64 * 1024**2,
                                 basis="finite generated-key/module allowance computed solely from frozen baseline and selected source commands")
                    atomic(expected_path, expected)
                    row["pre_build_expected_inventory"] = dict(path=str(expected_path), sha256=sha(expected_path))
                from .generated_inventory import prepare as body_inventory_plan, check as body_inventory_check
                body_expected = body_inventory_plan(index, active, mapping, dependency_artifacts=expected.get("dependency_artifacts") if expected_mode else None) if verify else None
                if verify:
                    atomic(out / "evidence" / f"body-inventory-{rebuilds:04d}-expected.json", body_expected)
                artifact_before = None
                if getattr(args, "finish_class_a", False):
                    from .reference_batches import artifact_snapshot
                    artifact_before = artifact_snapshot(candidate)
                atomic(
                    out / "checkpoint.json",
                    dict(
                        complete=False,
                        rebuild=rebuilds,
                        phase=phase,
                        last_verified_result=str(current),
                        active_edits=[asdict(e) for e in active],
                    ),
                )
                for module, path in candidate_modules.items():
                    desired = values[module]
                    if path.read_bytes() != desired:
                        runner.admit(
                            "write-edited-source",
                            out,
                            len(desired) + 65536,
                            basis="source replacement logical bytes",
                        )
                        tmp = path.with_suffix(".lean.stage1-pending")
                        tmp.write_bytes(desired)
                        tmp.replace(path)
                try:
                    with runner.phase(
                        "trial preserving final gate",
                        max(0, runner.deadline - time.monotonic() - reserve),
                    ):
                        with runner.phase(
                            "reference candidate rebuild",
                            min(
                                args.final_rebuild_seconds
                                if final
                                else args.rebuild_seconds,
                                max(
                                    0,
                                    runner.phase_deadline
                                    - time.monotonic()
                                    - inventory_seconds
                                    - (args.gate_seconds if verify else 0)
                                    - reporting_seconds,
                                ),
                            ),
                        ):
                            if warm_setup is not None:
                                from .reference_batches import setup_snapshot
                                if setup_snapshot(candidate, candidate_modules) != warm_setup:
                                    raise ValueError('private warm setup state changed before build')
                            builds = adapter.build(candidate, candidate_modules)
                            if warm_setup is not None:
                                if setup_snapshot(candidate, candidate_modules) != warm_setup:
                                    raise ValueError('private warm setup state changed during build; reuse forecast invalid')
                                row['warm_setup_unchanged'] = True
                        row["build_passed"] = True
                        with runner.phase(
                            "expected generated inventory" if expected_mode else "unchanged exact inventory", inventory_seconds
                        ):
                            actual = adapter.index(candidate, candidate_modules)
                            try:
                                if expected_mode:
                                    inventory_audit = check_expected(index, actual, active, expected)
                                    row["expected_generated_inventory"] = persist_inventory(
                                        f"inventory-{rebuilds:04d}", active, expected, actual,
                                        origin="fresh post-build inventory; pre-build allowance hash in trial receipt")
                                else:
                                    check_inventory(index, actual, active)
                                    inventory_audit = None
                            except ValueError:
                                gone = {k for e in active for k in e.keys}
                                expected = {
                                    r["module"]: {
                                        (
                                            tuple(d["key"]),
                                            d.get("canonical_module", r["module"]),
                                        )
                                        for d in r["declarations"]
                                        if tuple(d["key"]) not in gone
                                    }
                                    for r in index
                                }
                                observed = {
                                    r["module"]: {
                                        (
                                            tuple(d["key"]),
                                            d.get("canonical_module", r["module"]),
                                        )
                                        for d in r["declarations"]
                                    }
                                    for r in actual
                                }
                                difference = {
                                    m: dict(
                                        missing=sorted(
                                            expected.get(m, set())
                                            - observed.get(m, set()),
                                            key=repr,
                                        ),
                                        extra=sorted(
                                            observed.get(m, set())
                                            - expected.get(m, set()),
                                            key=repr,
                                        ),
                                    )
                                    for m in expected.keys() | observed.keys()
                                    if expected.get(m) != observed.get(m)
                                }
                                path = (
                                    out
                                    / "evidence"
                                    / f"inventory-diff-{rebuilds:04d}.json"
                                )
                                atomic(path, difference)
                                row["inventory_difference"] = str(path)
                                raise
                        row["inventory_passed"] = True
                        if verify:
                            inventory_audit = body_inventory_check(index, actual, active, body_expected)
                        if verify:
                            with runner.phase(
                                "unchanged complete kernel gate", args.gate_seconds
                            ):
                                gate = adapter.gate(
                                    candidate,
                                    candidate_modules,
                                    owners,
                                    ctx["versions"],
                                    baseline=ctx["trusted"],
                                    builds=builds, inventory_audit=inventory_audit,
                                )
                                gate = adapter.compare(
                                    candidate, baseline, owners, ctx["trusted"], gate
                                )
                                if gate.get("comparator", {}).get("status") == "failed":
                                    raise ValueError("Comparator rejected candidate")
                            atomic(out / "evidence" / f"gate-{rebuilds:04d}.json", gate)
                            verified_selection = frozenset(batch)
                            if phase == "B":
                                # Every B trial has a full gate. Preserve that
                                # exact state before another trial can mutate it.
                                verified_workspace = candidate
                                verified_batch = list(batch)
                                verified_gate = gate
                                saved = phase_out / f"verified-{rebuilds:04d}"
                                (saved / "evidence").mkdir(parents=True)
                                snapshot = saved / "candidate"
                                fingerprint = manifest(candidate)
                                try:
                                    clone_receipt = clone_baseline(
                                        candidate,
                                        snapshot,
                                        runner,
                                        candidate / ctx["packages_dir"],
                                        isolate_shared=True,
                                    )
                                    if manifest(snapshot) != fingerprint:
                                        raise ValueError(
                                            "verified checkpoint copy source mismatch"
                                        )
                                    verified_workspace = snapshot
                                    atomic(
                                        saved / "verified-copy.json",
                                        dict(
                                            source=str(candidate),
                                            gate=str(
                                                out
                                                / "evidence"
                                                / f"gate-{rebuilds:04d}.json"
                                            ),
                                            gate_sha256=sha(
                                                out
                                                / "evidence"
                                                / f"gate-{rebuilds:04d}.json"
                                            ),
                                            manifest_sha256=hashlib.sha256(
                                                json.dumps(
                                                    fingerprint, sort_keys=True
                                                ).encode()
                                            ).hexdigest(),
                                            clone_receipt=clone_receipt,
                                            edits=[asdict(e) for e in batch],
                                        ),
                                    )
                                except (
                                    BudgetExceeded,
                                    CommandFailed,
                                    ValueError,
                                    OSError,
                                ) as exc:
                                    row["snapshot_stop"] = str(exc)
                                    if (
                                        isinstance(exc, CommandFailed)
                                        and exc.receipt["exit_code"] < 0
                                    ):
                                        runner.stop()
                                    if snapshot.exists():
                                        cleanup_candidate(snapshot, saved, baseline)
                    row.update(passed=True, full_gate=verify)
                    return True
                except (BudgetExceeded, CommandFailed, ValueError) as exc:
                    failure = f"trial {rebuilds:04d}: {exc}"
                    row.update(passed=False, reason=failure)
                    if isinstance(exc, CommandFailed):
                        row["failure_receipt"] = exc.receipt
                        text = (out / "evidence" / exc.receipt["log"]).read_text(
                            errors="replace"
                        )
                        row["failure_excerpt"] = (
                            "\n".join(
                                s for s in text.splitlines() if "error:" in s.lower()
                            )[:8000]
                            or text[-3000:]
                        )
                        if exc.receipt["exit_code"] < 0:
                            runner.stop()
                            raise BudgetExceeded("unknown child signal; do not restart")
                    if isinstance(exc, BudgetExceeded):
                        raise
                    runner.check(out)
                    return False
                finally:
                    if artifact_before is not None and not row.get("passed"):
                        from .reference_batches import cleanup_failed_changes
                        row["failed_scratch_cleanup"] = cleanup_failed_changes(
                            candidate, artifact_before, out / "evidence", rebuilds
                        )
                    row.update(
                        wall_seconds=time.monotonic() - started,
                        free_after=shutil.disk_usage(out).free,
                    )
                    history.append(row)
                    atomic(out / "evidence" / f"trial-{rebuilds:04d}.json", row)
                    atomic(
                        out / "trial-summary.json",
                        [
                            {k: v for k, v in r.items() if k not in {"edits", "hints"}}
                            for r in history
                        ],
                    )

            def checkpoint(es, rs):
                atomic(
                    phase_out / "restore.json",
                    dict(
                        accepted_build_only=[asdict(e) for e in es],
                        restored=[
                            dict(**asdict(e), reason=why) for e, why in rs.items()
                        ],
                    ),
                )

            # Class A is exactly one all-at-once candidate unless it fails.
            # B starts by module groups in importing-leaf order, atomic hints+decl.
            groups = leaves_first(index, extra)
            if phase == "A" and getattr(args, "finish_class_a", False):
                from .reference_batches import BatchPlanner, inventory_recovery
                from .runtime import STOP_RESERVE

                planner = BatchPlanner(index, candidate, candidate_modules, runner,
                                       seed_root=ctx['current'] if warm_setup is not None else None,
                                       reuse_setup=warm_setup is not None)
                stats["batch_mode"] = "one private warm workspace; exact inventory per batch; unchanged full kernel gate before publication"
                stats["batches"] = []
                if getattr(args, "restore_inventory_from", None):
                    rejected, stats["inventory_recovery"] = inventory_recovery(
                        args.restore_inventory_from, ctx["identity"],
                        sha(args.references / "references.json.gz"), prior_plan,
                        extra, command_ids, ref["references"], absent_ids | selected_ids,
                    )
                    checkpoint([], rejected)
                    atomic(out / "inventory-recovery.json", stats["inventory_recovery"])
                finalization_margin = getattr(args, "a_finalization_growth_bytes", 1_500_000_000)
                try:
                    while True:
                        pending = [e for e in extra if e not in accepted]
                        if not pending or all(e in rejected for e in pending):
                            break
                        available = runner.free(out) - runner.minimum_free - STOP_RESERVE - finalization_margin
                        growth = min(args.build_growth_bytes, available)
                        if growth <= 0:
                            stats["recovery_stop"] = "no build write allowance above floor, shutdown reserve and configured gate/metadata margin"
                            break
                        batch, forecast = planner.choose(
                            pending, command_ids, ref["references"], growth,
                            args.a_affected_module_limit, excluded=rejected,
                            absent=absent_ids | selected_ids | {command_ids[e] for e in accepted},
                        )
                        forecast.update(number=len(stats["batches"]) + 1,
                                        remaining_commands=len(pending), free_before_bytes=runner.free(out),
                                        finalization_growth_margin_bytes=finalization_margin,
                                        command_ids=sorted({command_ids[e] for e in batch}))
                        stats["batches"].append(forecast)
                        atomic(out / "class-a-batches.json", stats["batches"])
                        if not batch:
                            stats["recovery_stop"] = "no remaining source-closed module group fits the measured write/affected-module bounds"
                            break
                        runner.space_estimates["build"] = forecast["prospective_growth_bytes"]
                        if attempt([*accepted, *batch]):
                            accepted.extend(batch)
                            checkpoint(accepted, rejected)
                            forecast["build_and_inventory_passed"] = True
                        else:
                            stats["classification_bug"] = "Class A batch failed; preserved diagnostics identify a classification gap"
                            forecast["build_and_inventory_passed"] = False
                            prefix = list(accepted)
                            added, rs = bisect_restore(
                                leaves_first(index, batch),
                                lambda es: attempt([*prefix, *es]),
                                lambda es, rs: checkpoint([*prefix, *es], {**rejected, **rs}),
                                failure_reason=lambda: failure or "class A batch failure",
                            )
                            accepted = [*prefix, *added]
                            rejected.update(rs)
                        forecast.update(free_after_bytes=runner.free(out), rebuilds_total=rebuilds)
                        atomic(out / "class-a-batches.json", stats["batches"])
                        planner.refresh()
                except (BudgetExceeded, CommandFailed) as exc:
                    saved = phase_out / "restore.json"
                    if saved.exists():
                        snap = json.loads(saved.read_text())
                        accepted = edits_from(snap["accepted_build_only"])
                        rejected = {edits_from([r])[0]: r["reason"] for r in snap["restored"]}
                    stats["recovery_stop"] = str(exc)
                if accepted and not runner.interrupted:
                    # All earlier batch states are explicitly build-only. The
                    # ordinary complete gate alone permits a result publication.
                    runner.space_estimates["build"] = min(args.build_growth_bytes,
                        max(1, runner.free(out) - runner.minimum_free - STOP_RESERVE - finalization_margin))
                    if not attempt(accepted, verify=True, final=True):
                        stats["classification_bug"] = "combined class A kernel gate failed; no new result published"
                        rejected.update({e: failure or "combined class A gate failed" for e in accepted})
                        accepted = []
                else:
                    accepted = []
            elif phase == "A" and attempt(extra, verify=True, initial=True):
                accepted = extra
            elif phase == "B":
                for start in range(0, len(groups), args.batch_modules):
                    batch_groups = groups[start : start + args.batch_modules]
                    batch = [e for group in batch_groups for e in group]
                    if attempt([*accepted, *batch], verify=True, initial=start == 0):
                        accepted.extend(batch)
                        checkpoint(accepted, rejected)
                        continue

                    def batch_attempt(es):
                        return attempt([*accepted, *es], verify=True)

                    try:
                        added, rs = bisect_restore(
                            batch_groups,
                            batch_attempt,
                            lambda es, rs: checkpoint(
                                [*accepted, *es], {**rejected, **rs}
                            ),
                            failure_reason=lambda: (
                                failure or "failed hint/declaration module group"
                            ),
                        )
                        accepted.extend(added)
                        rejected.update(rs)
                    except BudgetExceeded as exc:
                        saved = phase_out / "restore.json"
                        if saved.exists():
                            snap = json.loads(saved.read_text())
                            accepted = edits_from(snap["accepted_build_only"])
                            rejected = {
                                edits_from([r])[0]: r["reason"]
                                for r in snap["restored"]
                            }
                        stats["recovery_stop"] = str(exc)
                        break
                # All accepted B contexts were completely replayed. A failed
                # later batch cannot withdraw an immutable passing checkpoint.
                accepted = list(verified_batch)
            else:
                if phase == "A":
                    stats["classification_bug"] = (
                        "Class A trial failed; retained diagnostics require classifier correction"
                    )
                recovered = False
                diff = history[-1].get("inventory_difference")
                partition = (
                    inventory_partition(extra, json.loads(Path(diff).read_text()))
                    if phase == "A" and diff
                    else None
                )
                if partition:
                    retry, retained = partition
                    closed = closed_removals(
                        {command_ids[e] for e in retry},
                        {command_ids[e] for e in extra},
                        ref["references"],
                    )
                    retry = [e for e in retry if command_ids[e] in closed]
                    retained = [e for e in extra if command_ids[e] not in closed]
                    stats["inventory_partition"] = dict(
                        difference=diff,
                        restored_module_group=[asdict(e) for e in retained],
                        note="group retention, not individual necessity; exact full gate required",
                    )
                    if retry and attempt(retry, verify=True, initial=True):
                        accepted = retry
                        rejected = {
                            e: "restored inventory-implicated module group; individual necessity unresolved, see "
                            + diff
                            for e in retained
                        }
                        checkpoint(accepted, rejected)
                        recovered = True
                if not recovered:
                    try:
                        accepted, rejected = bisect_restore(
                            groups,
                            (lambda es: attempt(es, verify=True))
                            if history[-1].get("inventory_passed")
                            else attempt,
                            checkpoint,
                            failure_reason=lambda: (
                                failure or "initial class A module-group partition"
                            ),
                        )
                    except BudgetExceeded as exc:
                        saved = phase_out / "restore.json"
                        if saved.exists():
                            snap = json.loads(saved.read_text())
                            accepted = edits_from(snap["accepted_build_only"])
                            rejected = {
                                edits_from([r])[0]: r["reason"]
                                for r in snap["restored"]
                            }
                        stats["recovery_stop"] = str(exc)
                if (
                    accepted
                    and not runner.interrupted
                    and verified_selection != frozenset(accepted)
                ):
                    if not attempt(accepted, verify=True, final=True):
                        rejected.update(
                            {
                                e: "final combined unchanged gate failed"
                                for e in accepted
                            }
                        )
                        accepted = []
                elif runner.interrupted:
                    accepted = []
            if accepted:
                selected.extend(accepted)
                selected_ids.update(command_ids[e] for e in accepted)
                current, current_gate = (
                    (verified_workspace, verified_gate)
                    if phase == "B"
                    else (candidate, gate)
                )
                if phase == "A" and args.reuse_phase_workspace and not args.only_class:
                    saved = phase_out / "verified-A"
                    (saved / "evidence").mkdir(parents=True)
                    snapshot = saved / "candidate"
                    fingerprint = manifest(candidate)
                    try:
                        copy = clone_baseline(
                            candidate,
                            snapshot,
                            runner,
                            candidate / ctx["packages_dir"],
                            isolate_shared=True,
                        )
                        if manifest(snapshot) != fingerprint:
                            raise ValueError(
                                "A checkpoint copy differs from full-gate source"
                            )
                        atomic(
                            saved / "verified-copy.json",
                            dict(
                                source=str(candidate),
                                gate=str(
                                    out / "evidence" / f"gate-{rebuilds:04d}.json"
                                ),
                                gate_sha256=sha(
                                    out / "evidence" / f"gate-{rebuilds:04d}.json"
                                ),
                                manifest_sha256=tree_sha(fingerprint),
                                clone_receipt=copy,
                                edits=[asdict(e) for e in accepted],
                            ),
                        )
                        current = snapshot
                    except (BudgetExceeded, CommandFailed, ValueError, OSError) as exc:
                        stats["snapshot_stop"] = str(exc)
                        phase_reuse_blocked = True
                        if (
                            isinstance(exc, CommandFailed)
                            and exc.receipt["exit_code"] < 0
                        ):
                            runner.stop()
                        if snapshot.exists():
                            cleanup_candidate(snapshot, saved, baseline)
                phase_gates[phase] = gate
                stats.update(
                    status="passed unchanged full kernel gate",
                    accepted_commands=len(accepted),
                )
            else:
                stats.update(status="no new verified result", accepted_commands=0)
                if phase == "A":
                    working_candidate = None
            for e in extra:
                if e not in accepted:
                    rejected.setdefault(
                        e, "withdrawn by rebuild/time bound; necessity unproved"
                    )
            restored.update(rejected)
        except (BudgetExceeded, CommandFailed, ValueError, OSError) as exc:
            if phase == "A":
                working_candidate = None
            stats.update(
                status="stopped; retained prior verified result",
                reason=str(exc),
                accepted_commands=0,
            )
            if phase == "B" and verified_batch:
                accepted = list(verified_batch)
                selected.extend(e for e in accepted if e not in selected)
                selected_ids.update(command_ids[e] for e in accepted)
                current, current_gate = verified_workspace, verified_gate
                stats.update(
                    status="retained immutable full-kernel checkpoint after later stop",
                    accepted_commands=len(accepted),
                )
            restored.update({e: str(exc) for e in extra if e not in accepted})
        finally:
            stats.update(
                after=totals(selected, selected_ids),
                rebuilds_total=rebuilds,
                wall_seconds=time.monotonic() - began,
                free_after=shutil.disk_usage(out).free,
            )
            atomic(
                out / "reference-results.json",
                dict(
                    phases=phases, rebuilds=rebuilds, last_verified_result=str(current)
                ),
            )
            if (
                candidate.exists()
                and candidate != current
                and verified_selection is None
            ):
                if candidate.parent == phase_out:
                    cleanup_candidate(candidate, phase_out, baseline)
                else:
                    atomic(
                        phase_out / "cleanup-deferred.json",
                        dict(
                            path=str(candidate),
                            reason="private working path belongs to another phase/stopped run; preserve its checkpoint and existing receipts for final audit",
                        ),
                    )
        if runner.interrupted:
            break
    runner.deadline = overall_deadline
    values, hints = rendered(selected, selected_ids)
    # Bind every source byte, not just the declarations counted by the inventory.
    expected = dict(ctx["identity"]["files"])
    for m, value in values.items():
        expected[paths[m].relative_to(baseline).as_posix()] = hashlib.sha256(
            value
        ).hexdigest()
    if manifest(current) != expected:
        raise ValueError("final workspace differs from atomic hint/declaration plan")
    if current == ctx["current"]:
        current_gate = json.loads(json.dumps(current_gate))
        for reference in current_gate.get("solution_exports", {}).values():
            reference["path"] = str(
                (args.accepted_run / "evidence" / reference["path"]).resolve()
            )
        current_gate["retained_gate_reference"] = dict(
            path=str((args.accepted_run / "gate.json").resolve()),
            sha256=sha(args.accepted_run / "gate.json"),
        )
    if current == candidate and (args.working_candidate or args.reuse_phase_workspace or getattr(args, "finish_class_a", False)):
        atomic(
            current.parent / "published-workspace.json",
            dict(
                published_by=str(out),
                source_tree_sha256=tree_sha(expected),
                proof_trust="complete unchanged kernel gate; never reuse this workspace mutably",
            ),
        )
    if relaxation and relaxation.get("proposal_selection_input"):
        binding = relaxation["proposal_selection_input"]
        if sha(Path(binding["path"])) != binding["sha256"]:
            raise ValueError("proposal selection changed before publication")
    actual_published, inventory_binding = (None, None)
    if expected_mode:
        actual_published, inventory_binding = inventory_states[digest([asdict(e) for e in selected])]
        current_gate = {**current_gate, "expected_generated_inventory": inventory_binding}
    (out / "result").symlink_to(current, target_is_directory=True)
    atomic(
        out / "plan.json",
        dict(
            edits=[asdict(e) for e in selected],
            retention={},
            compiled_family_coverage=("source-exact-generated-audit-v1" if audit_generated else
                                      "expected-generated-v1" if expected_mode else "global-key"),
            expected_generated_inventory=inventory_binding,
            source_transform_schema="reference-hints-v1",
            hint_edits=hints,
            reference_input_sha256=sha(args.references / "references.json.gz"),
            original_classification_sha256=ref["inputs"]["original_sha256"],
            reference_removed_command_ids=sorted(selected_ids),
            generated_family_relaxation=(
                {k: v for k, v in relaxation.items() if k != "dropped_edges"}
                if relaxation else None),
        ),
    )
    report(
        out,
        ctx["package"],
        index,
        sources,
        selected,
        restored,
        {},
        current_gate,
        None,
        [],
        closure=set(sources),
        source_paths=paths,
        global_families=True,
        actual_index=actual_published,
    )
    if audit_generated:
        receipt = json.loads((out / "evidence" / inventory_binding["check"]["path"]).read_text())
        provenance = json.loads((out / "provenance.json").read_text())
        changes = {(x["module"], tuple(x["key"])): x for x in receipt["generated_changes"]}
        for module in provenance["modules"]:
            for decl in module["declarations"]:
                change = changes.get((module["module"], tuple(decl["key"])))
                if change:
                    decl["generated_change"] = change
                    decl["reason"] = "compiler-generated inventory change; source inventory exact; full gate mandatory"
        provenance["generated_inventory_audit"] = receipt
        atomic(out / "provenance.json", provenance)
    final = totals(selected, selected_ids)
    size = json.loads((out / "size.json").read_text())
    for scope in size["scopes"].values():
        for field in ("after", "after_declaration_pass"):
            scope[field].update(final)
            if expected_mode:
                scope[field]["known_compiled_declarations"] = final["declarations"]
        scope["reductions"]["declaration_pass"] = {
            k: scope["after_module_pass"][k] - final[k]
            for k in ("files", "lines", "declarations", "leanlean_tokens")
        }
    size["reference_passes"] = phases
    size["total"]["after"].update(final)
    for package in size["packages"].values():
        package["after"].update(final)
    atomic(out / "size.json", size)
    atomic(
        out / "hint-provenance.json",
        dict(
            edits=hints, stripped_hints=sum(len(h["stripped_entries"]) for h in hints)
        ),
    )
    result = dict(
        phases=phases,
        classes=ref["classes"],
        before=initial,
        after=final,
        removed_commands=len(selected_ids - initial_ids),
        stripped_hints=sum(len(h["stripped_entries"]) for h in hints),
        rebuilds=rebuilds,
        wall_seconds=time.monotonic() - began,
        peak_rss_bytes=runner.peak * 1024,
        minimum_free_bytes=runner.minimum_free_bytes,
        free_after=shutil.disk_usage(out).free,
        last_verified_result=str(current),
    )
    atomic(out / "reference-results.json", result)
    atomic(
        out / "checkpoint.json",
        dict(phase="done", complete=True, result=str(current), rebuilds=rebuilds),
    )
    print(json.dumps(result))
    if runner.interrupted:
        raise SystemExit(2)


def main(argv=None):
    p = arguments(__doc__)
    p.set_defaults(max_seconds=12600)
    p.add_argument("--references", type=Path, required=True)
    p.add_argument("--max-rebuilds", type=int, default=48)
    p.add_argument("--rebuild-seconds", type=int, default=1200)
    p.add_argument("--final-rebuild-seconds", type=int, default=1800)
    p.add_argument("--gate-seconds", type=int, default=2700)
    p.add_argument("--only-class", choices=["A", "B"])
    p.add_argument("--finish-class-a", action="store_true",
                   help="resume a verified descendant; source-closed disk-budgeted batches in one private workspace, full gate before publication")
    p.add_argument("--relax-generated-family", action="store_true",
                   help="drop conditional generated-realization edges only; source retention and the complete gate stay unchanged")
    p.add_argument("--all-relaxed-a", action="store_true",
                   help="try all canonical relaxed A commands together, including the previously retained A cohort")
    p.add_argument("--audit-generated-inventory", action="store_true",
                   help="exact source inventory; record all mapped compiler-generated helper changes, including retained owners; kernel/axioms/statements remain mandatory")
    p.add_argument('--generated-dependency-artifacts', type=Path,
                   help='cached source/.ilean/.olean records for dependency source anchors, frozen before build and rechecked at publication')
    p.add_argument("--expected-generated-inventory", action="store_true",
                   help="precompute finite generated-family disappearance/owner-move allowances from deleted source commands; all other inventory and kernel checks remain")
    p.add_argument("--retry-retained-a", action="store_true",
                   help="with generated relaxation, retry old live A commands instead of newly available A")
    p.add_argument("--retry-lexical", action="store_true",
                   help="optional bounded probe: drop unresolved lexical backstop edges only for explicit proposal IDs; resolved source references stay")
    p.add_argument("--proposal-ids", type=Path,
                   help="hash-bound explicit subset of this relaxed cohort; excluded source commands stay as retention anchors")
    p.add_argument("--classify-only", action="store_true",
                   help="validate frozen inputs and write relaxed classes without a candidate copy or build")
    p.add_argument("--a-affected-module-limit", type=int, default=640)
    p.add_argument("--a-finalization-growth-bytes", type=int, default=1_500_000_000,
                   help="additional finish-mode gate/metadata headroom; independent step admissions and the hard floor are unchanged")
    p.add_argument("--batch-modules", type=int, default=64)
    p.add_argument(
        "--working-candidate",
        type=Path,
        help="exact-source private A/candidate of a completed stopped run; artifacts remain unverified",
    )
    p.add_argument(
        "--reuse-phase-workspace",
        action="store_true",
        help="preserve immutable A copy, then keep the private build path for B",
    )
    p.add_argument(
        "--clone-identical-exports",
        action="store_true",
        help="capture and verify every fresh exporter byte with a copy-on-write seed",
    )
    p.add_argument(
        "--build-growth-bytes",
        type=int,
        help="measured conservative incremental build write allowance for admission",
    )
    p.add_argument(
        "--hint-build-growth-bytes",
        type=int,
        help="separate B rebuild write allowance for admission",
    )
    p.add_argument("--inventory-seconds", type=int)
    p.add_argument("--space-fallback-from", type=Path,
                   help="completed unchanged all-A space refusal; try a bounded source-closed leaf prefix")
    p.add_argument("--restore-inventory-from", type=Path,
                   help="finish A with conservative module-group retention from a completed unchanged inventory-failed run")
    p.add_argument("--fallback-module-limit", type=int, default=384)
    p.add_argument("--fallback-affected-module-limit", type=int, default=1200)
    p.add_argument(
        "--hint-seconds",
        type=int,
        help="independent B wall budget inside the overall run limit",
    )
    p.add_argument(
        "--class-a-seconds",
        type=int,
        help="A search budget; default 60%% of run, reserving B's remaining time",
    )
    args = p.parse_args(argv)
    if (
        args.minimum_free_bytes < MIN_FREE
        or not 0 < args.max_seconds <= 27000
        or min(
            args.max_rebuilds,
            args.rebuild_seconds,
            args.final_rebuild_seconds,
            args.gate_seconds,
            args.batch_modules,
            args.fallback_module_limit,
            args.fallback_affected_module_limit,
            args.a_affected_module_limit,
            args.inventory_seconds or min(600, args.gate_seconds),
        )
        <= 0
        or (args.class_a_seconds is not None and args.class_a_seconds <= 0)
        or (args.hint_seconds is not None and args.hint_seconds <= 0)
        or args.a_finalization_growth_bytes < 0
        or (args.build_growth_bytes is not None and args.build_growth_bytes <= 0)
        or (
            args.hint_build_growth_bytes is not None
            and args.hint_build_growth_bytes <= 0
        )
    ):
        p.error(
            "positive bounded budgets and the configured hard free-space floor required"
        )
    if args.working_candidate:
        args.working_candidate = args.working_candidate.absolute()
    if args.relax_generated_family and not args.finish_class_a:
        p.error("generated relaxation requires --finish-class-a and its bounded warm-clone plan")
    if (args.all_relaxed_a or args.expected_generated_inventory or args.audit_generated_inventory) and not args.relax_generated_family:
        p.error("all-relaxed-a and expected-generated-inventory require --relax-generated-family")
    if args.audit_generated_inventory and args.expected_generated_inventory:
        p.error("choose one generated inventory policy")
    if args.all_relaxed_a and (args.retry_retained_a or args.retry_lexical):
        p.error("all-relaxed-a requires a separate cohort from retained-A and lexical retries")
    if (args.retry_retained_a or args.classify_only or args.proposal_ids or args.retry_lexical) and not args.relax_generated_family:
        p.error("retry-retained-a, proposal-ids and classify-only require --relax-generated-family")
    if args.retry_lexical and (not args.proposal_ids or args.retry_retained_a):
        p.error("lexical retry requires --proposal-ids and a separate cohort from retained A")
    if args.generated_dependency_artifacts and not args.audit_generated_inventory:
        p.error('generated-dependency-artifacts requires --audit-generated-inventory')
    if args.finish_class_a and (args.only_class != "A" or not args.build_growth_bytes or args.space_fallback_from):
        p.error("finish-class-a requires --only-class A and a growth budget")
    if not args.finish_class_a and args.a_finalization_growth_bytes != 1_500_000_000:
        p.error("a-finalization-growth-bytes is only used by finish-class-a")
    if args.restore_inventory_from and not args.finish_class_a:
        p.error("restore-inventory-from requires finish-class-a")
    if args.space_fallback_from and (not args.build_growth_bytes or args.working_candidate or args.only_class == "B"):
        p.error("space fallback requires an explicit growth allowance and a fresh verified clone")
    run(args)


if __name__ == "__main__":
    main()
