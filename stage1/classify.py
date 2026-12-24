"""Classify retained root-package commands without parsing/elaborating Lean source."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import signal
import time

from .accounting import disjoint_output, retained_commands
from .adapter import PIN434, PIN434RC2, adapter_for, target_spec
from .core import import_closure, overlay
from .fastmap import classify, validate_sample, write_classification
from .probe import accepted_input
from .retained import load_cone, load_retained
from .runtime import MIN_FREE, Runner, atomic, manifest


def prepare(args, runner):
    targets = json.loads((args.resume_verified / "identity.json").read_text())["targets"]
    baseline, identity, index, trusted = load_retained(args.resume_verified, targets)
    requested, config = target_spec(args.targets, baseline)
    if requested != targets:
        raise ValueError("targets differ from retained baseline")
    adapter = adapter_for(baseline, runner, config, targets, "kernel", "opt-in full source-command sweep")
    if args.scope_module and not {r["module"] for r in index} <= import_closure(index, [args.scope_module]):
        raise ValueError("scope must rebuild every retained root-package module")
    if args.fresh_kernel_replay and (adapter.pin not in {PIN434, PIN434RC2} or not args.scope_module):
        raise ValueError("fresh kernel replay requires scoped Lean 4.34.0-rc2 or 4.34.1")
    adapter.closure_build = True
    adapter.scope_module = args.scope_module
    adapter.fresh_kernel_replay = args.fresh_kernel_replay
    with runner.phase("retained metadata preflight; no baseline build", 240):
        versions = adapter.preflight(baseline)
        package, paths, roots, packages_dir = adapter.discover(baseline)
    current, gate, fixed, expected = accepted_input(args.accepted_run, baseline, identity, index)
    if gate.get("tier") != "kernel":
        raise ValueError("sweep cannot downgrade a full-tier retained result")
    sources = {r["module"]: paths[r["module"]].read_bytes() for r in index}
    accepted_plan=json.loads((args.accepted_run/'plan.json').read_text())
    hints=accepted_plan.get('hint_edits',[])
    if hints and accepted_plan.get('source_transform_schema')!='reference-hints-v1':
        raise ValueError('unknown retained source transform')
    for module, data in sources.items():
        from .references import replay_hint_plan
        expected[paths[module].relative_to(baseline).as_posix()] = hashlib.sha256(
            replay_hint_plan(data,module,fixed,hints)).hexdigest()
    if manifest(current) != expected:
        raise ValueError("accepted workspace differs from verified source plan")
    reach, receipt = load_cone(args.reuse_cone_from, identity, baseline, "stream", versions)
    return dict(baseline=baseline, identity=identity, index=index, trusted=trusted,
                adapter=adapter, versions=versions, package=package, paths=paths,
                packages_dir=packages_dir, current=current, gate=gate, fixed=fixed,
                sources=sources, reach=reach, cone_receipt=receipt, config=config, targets=targets,
                accepted_plan=accepted_plan)


def arguments(description):
    p = argparse.ArgumentParser(description=description)
    for name in ("resume-verified", "accepted-run", "reuse-cone-from", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--targets", required=True)
    p.add_argument("--scope-module")
    p.add_argument("--fresh-kernel-replay", action="store_true")
    p.add_argument("--inventory-from", type=Path, action="append", default=[])
    p.add_argument("--minimum-free-bytes", type=int, default=max(15_000_000_000, MIN_FREE))
    p.add_argument("--max-seconds", type=int, default=1800)
    return p


def run(args):
    out = disjoint_output(args.out, [args.resume_verified, args.resume_verified / "work",
                                    args.accepted_run, args.accepted_run / "result",
                                    args.reuse_cone_from, *args.inventory_from])
    if out.exists() and any(out.iterdir()):
        raise ValueError("classification output must be empty")
    evidence = out / "evidence"
    evidence.mkdir(parents=True)
    runner = Runner(evidence, args.max_seconds, minimum_free=args.minimum_free_bytes)
    signal.signal(signal.SIGTERM, runner.stop)
    began = time.monotonic()
    ctx = prepare(args, runner)
    data = classify(ctx["index"], ctx["reach"]["cone"], ctx["sources"], ctx["paths"],
                    ctx["baseline"], ctx["fixed"], runner)
    inventories, references = {}, {}
    for previous in args.inventory_from:
        commands, refs = retained_commands(previous, ctx["identity"], ctx["versions"])
        inventories.update(commands)
        references.update(refs)
    write_classification(out, data)
    independently_mapped = {(mod, tuple(k)) for mod, rows in inventories.items()
                            for cmd in rows for k in cmd["keys"]}
    population = sum((r["module"], tuple(r["key"])) in independently_mapped
                     for r in data["records"])
    validation = validate_sample(data, inventories, size=min(200, population))
    if data["edits"] and not population:
        raise ValueError("no independent source inventory available for proposed deletions")
    atomic(out / "sample-validation.json", validation)
    atomic(out / "identity.json", ctx["identity"])
    data["inputs"] = {"baseline": str(args.resume_verified.resolve()),
                      "accepted": str(args.accepted_run.resolve()),
                      "cone": ctx["cone_receipt"], "inventories": references}
    data["fixed"] = [asdict(e) for e in ctx["fixed"]]
    data["summary"].update(wall_seconds=time.monotonic() - began,
                            peak_rss_bytes=runner.peak * 1024,
                            minimum_free_bytes=runner.minimum_free_bytes,
                            sample_agreement=f"{validation['agreed']}/{validation['sample_size']}")
    write_classification(out, data)
    if not validation["passed"]:
        raise ValueError("independent sample disagrees; inspect before running sweep")
    print(json.dumps(data["summary"]))


def main(argv=None):
    p = arguments(__doc__)
    args = p.parse_args(argv)
    if args.minimum_free_bytes < MIN_FREE or not 0 < args.max_seconds <= 27000:
        p.error("configured free-space floor and positive bounded wall budget required")
    run(args)


if __name__ == "__main__":
    main()
