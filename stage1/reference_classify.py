"""Classify original sweep proposals using compiled syntactic references."""

from dataclasses import asdict
import gzip
import json
import signal
import time

from .accounting import disjoint_output
from .classify import arguments, prepare
from .references import graph, write_graph, observed_barriers, observed_module_groups
from .runtime import MIN_FREE, Runner, atomic, sha


def run(args):
    out = disjoint_output(
        args.out,
        [
            args.resume_verified,
            args.resume_verified / "work",
            args.accepted_run,
            args.accepted_run / "result",
            args.reuse_cone_from,
            args.original_classification,
        ],
    )
    if out.exists() and any(out.iterdir()):
        raise ValueError("reference output must be empty")
    (out / "evidence").mkdir(parents=True)
    runner = Runner(
        out / "evidence", args.max_seconds, minimum_free=args.minimum_free_bytes
    )
    signal.signal(signal.SIGTERM, runner.stop)
    began = time.monotonic()
    ctx = prepare(args, runner)
    with gzip.open(args.original_classification / "classification.json.gz", "rt") as f:
        mapping = json.load(f)
    if (
        json.loads((args.original_classification / "identity.json").read_text())
        != ctx["identity"]
    ):
        raise ValueError("original classification identity differs")
    if not json.loads(
        (args.original_classification / "sample-validation.json").read_text()
    )["passed"]:
        raise ValueError("original independent mapping sample did not pass")
    from .fastmap import classify
    from .sweep import edits_from

    fresh = classify(
        ctx["index"],
        ctx["reach"]["cone"],
        ctx["sources"],
        ctx["paths"],
        ctx["baseline"],
        edits_from(mapping["fixed"]),
        runner,
    )
    for field in ("edits", "commands", "records", "ilean_evidence"):
        if json.loads(json.dumps(fresh[field])) != mapping[field]:
            raise ValueError("original mapping changed: " + field)
    barriers = [b for previous in args.sweep_run for b in observed_barriers(previous)]
    for previous in args.sweep_run:
        if json.loads((previous / "identity.json").read_text()) != ctx["identity"]:
            raise ValueError("prior inventory failure uses a different baseline")
    groups = [
        g for previous in args.sweep_run for g in observed_module_groups(previous)
    ]
    generation_guard = not getattr(args, "no_generation_guard", False)
    tentative = graph(
        mapping,
        ctx["sources"],
        ctx["paths"],
        ctx["baseline"],
        ctx["fixed"],
        runner,
        barriers=barriers,
        imports={r["module"]: r["imports"] for r in ctx["index"]},
        generation_guard=generation_guard,
        inventory_groups=groups,
    )
    from .reference_syntax import parse_consumers, load_syntax, consumer_commands

    syntax = None
    if args.reuse_syntax_from:
        syntax_evidence = json.loads(
            (args.reuse_syntax_from / "syntax-evidence.json").read_text()
        )
        syntax = load_syntax(syntax_evidence, ctx, mapping)
        required = {c["id"] for c in consumer_commands(ctx, mapping, tentative)}
        if not required <= set(syntax):
            syntax = None
        else:
            atomic(out / "syntax-evidence.json", syntax_evidence)
    if syntax is None:
        syntax, syntax_evidence = parse_consumers(ctx, mapping, tentative, runner, out)
    result = graph(
        mapping,
        ctx["sources"],
        ctx["paths"],
        ctx["baseline"],
        ctx["fixed"],
        runner,
        barriers=barriers,
        imports={r["module"]: r["imports"] for r in ctx["index"]},
        syntax=syntax,
        generation_guard=generation_guard,
        inventory_groups=groups,
        detailed_positions=True,
    )
    result["syntax_evidence"] = syntax_evidence
    result["inputs"] = dict(
        original_classification=str(args.original_classification.resolve()),
        original_sha256=sha(args.original_classification / "classification.json.gz"),
        accepted=str(args.accepted_run.resolve()),
        accepted_plan_sha256=sha(args.accepted_run / "plan.json"),
        cone=ctx["cone_receipt"],
        fixed=[asdict(e) for e in ctx["fixed"]],
    )
    result.update(
        wall_seconds=time.monotonic() - began,
        peak_rss_bytes=runner.peak * 1024,
        minimum_free_bytes=runner.minimum_free_bytes,
    )
    runner.admit(
        "export-reference-graph",
        out,
        512 * 1024 * 1024,
        basis="bounded compressed graph and report output",
    )
    write_graph(out, result)
    atomic(out / "identity.json", ctx["identity"])
    print(json.dumps(result["classes"]))


def main(argv=None):
    p = arguments(__doc__)
    p.add_argument(
        "--original-classification", type=__import__("pathlib").Path, required=True
    )
    p.add_argument(
        "--sweep-run", type=__import__("pathlib").Path, action="append", default=[]
    )
    p.add_argument("--reuse-syntax-from", type=__import__("pathlib").Path)
    p.add_argument(
        "--no-generation-guard",
        action="store_true",
        help="legacy diagnostic only; generated-family potential creators otherwise retained",
    )
    args = p.parse_args(argv)
    if args.minimum_free_bytes < MIN_FREE or not 0 < args.max_seconds <= 27000:
        p.error("positive bounded time and configured hard free-space floor required")
    run(args)


if __name__ == "__main__":
    main()
