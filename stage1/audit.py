"""Read-only cone accounting over retained verified builds and completed plans."""

import argparse
from dataclasses import asdict
import gzip
import hashlib
import json
import tomllib

from .accounting import account, disjoint_output, retained_commands
from .core import overlay, read_sources
from .probe import accepted_input
from .retained import load_cone, load_retained
from .runtime import atomic, manifest, sha


def audit(retained, cone_run, published, inventory_from, out):
    out = disjoint_output(out, [retained, retained / "work", cone_run,
                                published, published / "result", inventory_from])
    if out.exists() and any(out.iterdir()):
        raise ValueError("choose an empty audit output; prior evidence is preserved")
    targets = json.loads((retained / "identity.json").read_text())["targets"]
    root, identity, index, trusted = load_retained(retained, targets)
    reach, receipt = load_cone(cone_run, identity, root, "stream", trusted["versions"])
    commands, references = retained_commands(inventory_from, identity, trusted["versions"])
    current, gate, selected, expected = accepted_input(published, root, identity, index)
    configs = sorted((retained / "evidence").glob("*-lake-config.toml"))
    if not configs:
        raise ValueError("retained resolved Lake configuration is missing")
    discovered, _ = read_sources(root, tomllib.loads(configs[-1].read_text()))
    paths = {r["module"]: discovered[r["module"]] for r in index}
    sources = {m: p.read_bytes() for m, p in paths.items()}
    for m, data in sources.items():
        expected[paths[m].relative_to(root).as_posix()] = hashlib.sha256(
            overlay(data, [e for e in selected if e.module == m])).hexdigest()
    if manifest(current) != expected:
        raise ValueError("published source differs from its verified plan")
    plan = published / "plan.json"
    plan_data = json.loads(plan.read_text()) if plan.exists() else {}
    reasons = plan_data.get("retention", {})
    actual_index = None
    if plan_data.get("compiled_family_coverage") in {"expected-generated-v1", "source-exact-generated-audit-v1"}:
        from .expected_inventory import load_publication
        actual_index = load_publication(published, index, selected, plan_data)
    result = account(index, reach["cone"], commands, sources, selected, reasons,
                     global_families=plan_data.get("compiled_family_coverage") == "global-key",
                     actual_index=actual_index)
    result["inputs"] = {"retained": str(retained), "cone_run": str(cone_run), "published": str(published),
                        "inventory_from": str(inventory_from), "identity_sha256": sha(retained / "identity.json"),
                        "gate_sha256": sha(published / "gate.json"), "cone": receipt,
                        "inventory_artifacts": references, "selected": [asdict(e) for e in selected]}
    out.mkdir(parents=True, exist_ok=True)
    records = result.pop("records")
    with gzip.open(out / "declarations.json.gz", "wt") as stream:
        json.dump(records, stream, sort_keys=True)
    result["records_sha256"] = sha(out / "declarations.json.gz")
    atomic(out / "summary.json", result)
    text = ["# Cone accounting", "", result["unit"], "",
            f"Closure: {result['closure_declarations']:,}; target cone within the closure: {result['target_cone_declarations']:,}.",
            f"Outside cone and kept: {result['outside_cone_kept']:,} ({result['outside_cone_kept_fraction']:.2%}).", "",
            "Reasons are exclusive and follow planner precedence: shared ownership, module inventory availability/agreement, then command syntax.",
            "An ownership mismatch can mask an instance/attribute reason; zero in a later bucket does not mean the syntax is absent.",
            "Uninspected modules are explicitly counted under other; no syntax category is guessed.", "",
            "| Bucket | Declaration records |", "|---|---:|"]
    text += [f"| {b} | {v['count']:,} |" for b, v in result["buckets"].items()]
    text += ["", result["whole_module_rule_note"], ""]
    for b, v in result["buckets"].items():
        text += ["## " + b, "", f"{v['count']:,} records. Ten examples, or all available when fewer:", ""]
        text += [f"- `{r['name']}` — `{r['module']}`; {r['reason']}" for r in v["examples"]] or ["None."]
        text += ["", "Reason totals: " + json.dumps(v["reasons"], sort_keys=True), ""]
    (out / "REPORT.md").write_text("\n".join(text))
    return result


def main():
    from pathlib import Path
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("retained", "cone-run", "published", "inventory-from", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    args = p.parse_args()
    audit(args.retained, args.cone_run, args.published, args.inventory_from, args.out)


if __name__ == "__main__":
    main()
