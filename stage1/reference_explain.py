"""Read-only class C dependency ledger and conservative policy counterfactuals.

Counterfactuals are graph calculations, not permissions or accepted deletions.
No elaborator, Lake build, cone computation or proof gate is invoked.
"""

import argparse
import gzip
import hashlib
import json
import os
import resource
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

from .accounting import disjoint_output
from .references import fixed_point, graph, replay_hint_plan
from .runtime import (
    RSS_KIB,
    BudgetExceeded,
    Runner,
    atomic,
    manifest,
    process_tree_rss,
    sha,
)
from .sweep import edits_from

GENERATION = {
    "other:potential_generated_realization",
    "other:observed_generated_realization",
    "other:unresolved_generated_inventory_group",
}
RULES = [
    "syntax_attribute_scoped_initialize",
    "instance",
    "unmapped_command",
    "generated_helper_of_cone_command",
    "generated_helper_guard",
    "unmapped_source_position",
    "unresolved_lexical_backstop",
    "unproposed_ordinary_command",
    "withdrawn_class_A",
    "proof_hint_retention",
]


class AnalysisRunner(Runner):
    """Bound the read-only Python graph too, including its own resident memory."""

    def check(self, cwd):
        super().check(cwd)
        high = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        high_kib = high // 1024 if sys.platform == "darwin" else high
        self.peak = max(self.peak, process_tree_rss(os.getpid()), high_kib)
        if self.peak > RSS_KIB:
            raise BudgetExceeded("analysis RSS budget exhausted")


def dump_gzip(path, obj):
    with gzip.open(path, "wt") as out:
        json.dump(obj, out, sort_keys=True)


def read_gzip(path):
    with gzip.open(path, "rt") as source:
        return json.load(source)


def relaxation(
    rule, universe, extra_ids, commands, edges, absent, *, retained_a=(), hint_only=()
):
    """Relax exactly one policy in a source graph, never a cone constant.

    Retained referrers become eligible; their own callers can still keep them.
    Guard rows remove only that named kind of conservative graph edge.
    This function performs no edits and certifies no proof.
    """
    newly_eligible = set()
    allowed = set(extra_ids) - set(absent)
    allowed = {cid for cid in allowed if not commands[cid].get("cone_keys")}
    if rule in {"syntax_attribute_scoped_initialize", "instance", "unmapped_command"}:
        bucket = "unmapped" if rule == "unmapped_command" else rule
        newly_eligible = {cid for cid in allowed if commands[cid]["bucket"] == bucket}
    elif rule == "unproposed_ordinary_command":
        newly_eligible = {
            cid for cid in allowed if commands[cid]["bucket"] == "deletable"
        }
    elif rule == "withdrawn_class_A":
        newly_eligible = set(retained_a) - set(absent)
        newly_eligible = {
            cid for cid in newly_eligible if not commands[cid].get("cone_keys")
        }
    effective = edges
    if rule == "generated_helper_guard":
        effective = [e for e in edges if e["kind"] not in GENERATION]
    elif rule == "unmapped_source_position":
        effective = [
            e for e in edges if e["consumer"] is not None or e["kind"] in GENERATION
        ]
    elif rule == "unresolved_lexical_backstop":
        effective = [e for e in edges if e["kind"] != "unresolved_lexical_reference"]
    elif rule == "proof_hint_retention":
        hint_only = set(hint_only)
        effective = [
            e for e in edges if not (e["producer"] in hint_only and e.get("strippable"))
        ]
    elif rule not in RULES:
        raise ValueError("unknown retention policy")
    return fixed_point(
        set(universe) | newly_eligible, effective, absent
    ), newly_eligible


def expanded_policy_commands(mapping, original):
    """Keep zero-constant source anchors eligible in policy counterfactuals too."""
    expanded = [dict(e) for e in mapping["edits"]]
    extra_ids = set()
    for c in mapping["commands"]:
        if c["id"] in original or c["cone_keys"]:
            continue
        extra_ids.add(c["id"])
        if not c["records"]:
            continue
        members = [mapping["records"][i] for i in c["records"]]
        keys = sorted({tuple(r["key"]) for r in members}, key=repr)
        for alias in c["aliases"]:
            expanded.append(
                {
                    "module": alias,
                    "start": c["start"],
                    "end": c["end"],
                    "keys": keys,
                    "whole": False,
                }
            )
    return expanded, extra_ids


def explain(project, baseline, refs, accepted, out):
    began = time.monotonic()
    out = disjoint_output(
        out, [baseline, baseline / "work", refs, accepted, accepted / "result"]
    )
    if out.exists() and any(out.iterdir()):
        raise ValueError(
            "explanation output must be empty; existing evidence is preserved"
        )
    (out / "evidence").mkdir(parents=True)
    runner = AnalysisRunner(out / "evidence", 3600, minimum_free=15_000_000_000)
    runner.check(out)
    ref = read_gzip(refs / "references.json.gz")
    mapping_dir = Path(ref["inputs"]["original_classification"])
    assert (
        sha(mapping_dir / "classification.json.gz") == ref["inputs"]["original_sha256"]
    )
    mapping = read_gzip(mapping_dir / "classification.json.gz")
    assert not ref["metadata_errors"]
    identity = json.loads((baseline / "identity.json").read_text())
    assert (
        identity
        == json.loads((refs / "identity.json").read_text())
        == json.loads((accepted / "identity.json").read_text())
    )
    gate = json.loads((accepted / "gate.json").read_text())
    assert gate["passed"]
    result_summary = json.loads((accepted / "reference-results.json").read_text())
    restore_path = accepted / "A/restore.json"
    restored = {}
    if restore_path.exists():
        for row in json.loads(restore_path.read_text()).get("restored", []):
            restored[row["module"], row["start"], row["end"]] = row["reason"]
    root = (baseline / "work").resolve()
    commands = {c["id"]: c for c in mapping["commands"]}
    old_rows = {r["command_id"]: r for r in ref["commands"]}
    original = set(old_rows)
    cuts = edits_from(json.loads((accepted / "plan.json").read_text())["edits"])
    absent = {
        c["id"]
        for c in commands.values()
        if any(
            e.module in c["aliases"] and e.start <= c["start"] and c["end"] <= e.end
            for e in cuts
        )
    }
    source_paths = {c["module"]: root / c["path"] for c in commands.values()}
    index = [
        r
        for r in json.loads((baseline / "provenance.json").read_text())["modules"]
        if r.get("compiled_inventory") != "unavailable"
    ]
    for row in index:
        module = row["module"]
        if module not in source_paths:
            candidates = [
                root / p / (module.replace(".", "/") + ".lean")
                for p in ("", "src", "lean")
            ]
            candidates = [p for p in candidates if p.is_file()]
            assert len(candidates) == 1, (module, candidates)
            source_paths[module] = candidates[0]
    sources = {m: p.read_bytes() for m, p in source_paths.items()}
    assert manifest(root) == identity["files"], "baseline source changed"
    accepted_plan = json.loads((accepted / "plan.json").read_text())
    expected = dict(identity["files"])
    for module, data in sources.items():
        value = replay_hint_plan(
            data, module, cuts, accepted_plan.get("hint_edits", [])
        )
        expected[source_paths[module].relative_to(root).as_posix()] = hashlib.sha256(
            value
        ).hexdigest()
    actual_result = (accepted / "result").resolve()
    assert manifest(actual_result) == expected, "accepted source plan changed"
    for c in commands.values():
        assert hashlib.sha256(sources[c["module"]]).hexdigest() == c["source_sha256"]
    for module, binding in mapping["ilean_evidence"].items():
        p = root / ".lake/build/lib/lean" / (module.replace(".", "/") + ".ilean")
        assert sha(p) == binding["sha256"], module
    direct_cone = set()
    for r in mapping["records"]:
        c = commands.get(r["command_id"])
        if c and r["in_cone"] and r["name"] in c["anchors"]:
            direct_cone.add(c["id"])

    def reason(cid):
        if cid is None:
            return "unmapped_source_position"
        c = commands[cid]
        if cid in direct_cone:
            return "in_cone"
        if c["cone_keys"]:
            return "generated_helper_of_cone_command"
        if c["bucket"] == "syntax_attribute_scoped_initialize":
            return "syntax_attribute_scoped_initialize"
        if c["bucket"] == "instance":
            return "instance"
        if c["bucket"] == "unmapped":
            return "unmapped_command"
        if cid in old_rows:
            return {
                "A": "other:class_A_not_accepted",
                "B": "other:class_B_hint_removal_not_accepted",
                "C": "other:class_C_dependency",
            }[old_rows[cid]["classification"]]
        return "unproposed_ordinary_command"

    C_all = {cid for cid, row in old_rows.items() if row["classification"] == "C"}
    C_live = C_all - absent
    byproducer = defaultdict(list)
    for i, e in enumerate(ref["references"]):
        if e["consumer"] not in absent:
            byproducer[e["producer"]].append((i, e))
    ledger = []
    referrers = {}
    category_commands = defaultdict(set)
    scores = defaultdict(set)
    resolved_scores = defaultdict(set)
    lexical_scores = defaultdict(set)
    generation_scores = defaultdict(set)
    for cid in sorted(C_all):
        row = old_rows[cid]
        groups = defaultdict(list)
        guards = []
        if cid not in absent:
            for i, e in byproducer[cid]:
                if e["consumer"] is None:
                    rule = (
                        "generated_helper_guard"
                        if e["kind"] in GENERATION
                        else "unmapped_source_position"
                    )
                    guards.append(
                        {
                            "edge_index": i,
                            "rule": rule,
                            "kind": e["kind"],
                            "module": e.get("module"),
                            "path": e.get("path"),
                            "line": e.get("line"),
                        }
                    )
                    category_commands[rule].add(cid)
                    continue
                relationship = (
                    "conditional_generated_family_dependency"
                    if e["kind"] in GENERATION
                    else "source_reference"
                )
                groups[e["consumer"], relationship].append(i)
                category_commands[reason(e["consumer"])].add(cid)
                scores[e["consumer"]].add(cid)
                if relationship == "conditional_generated_family_dependency":
                    generation_scores[e["consumer"]].add(cid)
                elif e.get("evidence") == "ilean":
                    resolved_scores[e["consumer"]].add(cid)
                elif e["kind"] == "unresolved_lexical_reference":
                    lexical_scores[e["consumer"]].add(cid)
        rows = []
        for (consumer, relationship), indices in sorted(groups.items()):
            c = commands[consumer]
            referrers[str(consumer)] = {
                "command_id": consumer,
                "names": c["anchors"],
                "module": c["module"],
                "path": c["path"],
                "start": c["start"],
                "end": c["end"],
                "why_survives": reason(consumer),
                "mapping_reason": c["reason"],
                "cone_keys": c["cone_keys"],
                "recorded_A_restore_reason": next(
                    (
                        restored[a, c["start"], c["end"]]
                        for a in c["aliases"]
                        if (a, c["start"], c["end"]) in restored
                    ),
                    None,
                ),
            }
            rows.append(
                {
                    "consumer_id": consumer,
                    "relationship": relationship,
                    "why_survives": reason(consumer),
                    "edge_indices": indices,
                    "compiled_resolved_reference_count": sum(
                        ref["references"][i].get("evidence") == "ilean" for i in indices
                    ),
                    "lexical_possible_reference_count": sum(
                        ref["references"][i]["kind"] == "unresolved_lexical_reference"
                        for i in indices
                    ),
                }
            )
        ledger.append(
            dict(
                **{
                    k: row[k]
                    for k in [
                        "command_id",
                        "module",
                        "path",
                        "start",
                        "end",
                        "names",
                        "lines",
                        "leanlean_tokens",
                        "compiled_records",
                    ]
                },
                currently_removed=cid in absent,
                referrers=rows,
                noncommand_guards=guards,
                frozen_surviving_reference_indices=row["surviving_references"]
                if cid in absent
                else None,
            )
        )

    # Expand only non-cone policy-retained source commands, so their own surviving
    # callers remain visible when a retention rule is relaxed. Retained referrers
    # are NOT simply assumed to disappear. The original conservative C edges stay
    # exact; new producer edges supply the additional referrer dependency graph.
    expanded, extra_ids = expanded_policy_commands(mapping, original)
    cache = out / "extended-reference-edges.json.gz"
    inputs = {
        "frozen_reference_sha256": sha(refs / "references.json.gz"),
        "mapping_sha256": sha(mapping_dir / "classification.json.gz"),
        "extra_command_ids": sorted(extra_ids),
        "analysis_helper_sha256": sha(Path(__file__)),
        "references_helper_sha256": sha(
            Path(sys.modules["stage1.references"].__file__)
        ),
    }
    if cache.exists():
        data = read_gzip(cache)
        assert data["inputs"] == inputs
        added = data["references"]
    else:
        analytic = {**mapping, "edits": expanded}
        extended = graph(
            analytic,
            sources,
            source_paths,
            root,
            edits_from(ref["inputs"]["fixed"]),
            runner,
            barriers=ref.get("compiled_environment_barriers", []),
            imports={r["module"]: r["imports"] for r in index},
            generation_guard=ref.get("generation_guard", False),
            inventory_groups=ref.get("inventory_groups", []),
        )
        assert not extended["metadata_errors"], extended["metadata_errors"][:5]
        added = [e for e in extended["references"] if e["producer"] not in original]
        runner.admit(
            "export-counterfactual-edges",
            out,
            256 * 1024**2,
            basis="bounded compressed read-only dependency evidence",
        )
        dump_gzip(cache, {"inputs": inputs, "references": added})
        del extended
    edges = [*ref["references"], *added]
    retained_a = {
        cid for cid in original - absent if old_rows[cid]["classification"] == "A"
    }
    hint_only = {
        cid for cid in original - absent if old_rows[cid]["classification"] == "B"
    }
    # An A command still present because of a resource withdrawal is a real
    # surviving anchor. Do not silently relax that policy in every other row.
    universe = original - absent - retained_a
    initial = fixed_point(universe, edges, absent)
    assert all(initial[cid] == "C" for cid in C_live), "frozen live C partition changed"

    def measure(ids):
        return {
            "commands": len(ids),
            "lines": sum(old_rows[c]["lines"] for c in ids),
            "leanlean_tokens": sum(old_rows[c]["leanlean_tokens"] for c in ids),
        }

    relaxed = []
    for rule in RULES:
        classes, newly_eligible = relaxation(
            rule,
            universe,
            extra_ids,
            commands,
            edges,
            absent,
            retained_a=retained_a,
            hint_only=hint_only,
        )
        moved = {cid for cid in C_live if classes[cid] == "A"}
        # Additional explicitly optimistic bound: erase every non-cone source anchor
        # of this policy, even if it has callers. This bound is not the main answer.
        upper = set(moved)
        if newly_eligible:
            optimistic = fixed_point(universe, edges, absent | newly_eligible)
            upper = {cid for cid in C_live if optimistic[cid] == "A"}
            assert moved <= upper
        relaxed.append(
            {
                "rule": rule,
                "newly_eligible_referrer_commands": len(newly_eligible),
                "c_to_a": measure(moved),
                "command_ids": sorted(moved),
                "all_rule_anchors_vanish_upper_bound": measure(upper),
                "note": "hypothetical graph result only; cone and all other retention policies remain fixed; full unchanged inventory/kernel gate still required for any real edit",
            }
        )

    # Ultimately anchored reasons for C dependencies. Edges point from a possible
    # deleted producer to the consumer that requires it. Policy anchors propagate
    # backwards through surviving C/B chains, including mutually dependent cycles.
    dependencies = defaultdict(set)
    labels = defaultdict(set)
    for e in ref["references"]:
        p, c = e["producer"], e["consumer"]
        if p in absent or c in absent:
            continue
        if c is None:
            labels[p].add(
                "generated_helper_guard"
                if e["kind"] in GENERATION
                else "unmapped_source_position"
            )
        elif c in universe and old_rows[c]["classification"] in "BC":
            dependencies[c].add(p)
        else:
            labels[p].add(reason(c))
    q = deque(labels)
    while q:
        cid = q.popleft()
        for producer in dependencies[cid]:
            difference = labels[cid] - labels[producer]
            if difference:
                labels[producer].update(difference)
                q.append(producer)
    for row in ledger:
        row["ultimate_anchor_rules"] = (
            sorted(labels[row["command_id"]]) if not row["currently_removed"] else []
        )
    for key, value in referrers.items():
        value["ultimate_anchor_rules"] = sorted(labels[int(key)])
        value["class_c_ledger_command_id"] = int(key) if int(key) in C_all else None
    assert all(
        row["currently_removed"] or row["referrers"] or row["noncommand_guards"]
        for row in ledger
    )
    assert all(
        row["currently_removed"] or row["ultimate_anchor_rules"] for row in ledger
    ), "unexplained survivor chain"
    covered = set().union(*category_commands.values()) if category_commands else set()
    assert covered == C_live, (len(covered), len(C_live))

    top = []
    for cid, targets in sorted(
        scores.items(),
        key=lambda kv: (-sum(old_rows[t]["lines"] for t in kv[1]), -len(kv[1]), kv[0]),
    )[:20]:
        top.append(
            dict(
                **referrers[str(cid)],
                direct_class_c=measure(targets),
                compiled_resolved_class_c=measure(resolved_scores[cid]),
                lexical_possible_class_c=measure(lexical_scores[cid]),
                conditional_generated_class_c=measure(generation_scores[cid]),
                class_c_command_ids=sorted(targets),
            )
        )
    runner.check(out)
    info = {
        "project": project,
        "analysis_helper_sha256": sha(Path(__file__)),
        "frozen_reference": str(refs / "references.json.gz"),
        "frozen_reference_sha256": sha(refs / "references.json.gz"),
        "original_classification": str(mapping_dir / "classification.json.gz"),
        "original_classification_sha256": sha(mapping_dir / "classification.json.gz"),
        "accepted_run": str(accepted),
        "accepted_plan_sha256": sha(accepted / "plan.json"),
        "accepted_gate_sha256": sha(accepted / "gate.json"),
        "accepted_phase_A_status": result_summary.get("phases", {})
        .get("A", {})
        .get("status"),
        "accepted_phase_A_recovery_stop": result_summary.get("phases", {})
        .get("A", {})
        .get("recovery_stop"),
        "canonical_c": measure(C_all),
        "live_c": measure(C_live),
        "previously_removed_c": measure(C_all & absent),
        "direct_survival_rules": {
            k: measure(v) for k, v in sorted(category_commands.items())
        },
        "relaxations": relaxed,
        "top20_referrers": top,
        "additional_retention_source_commands": len(extra_ids),
        "additional_retention_command_producers": sum(bool(commands[c]["records"]) for c in extra_ids),
        "additional_zero_record_policy_anchors": sum(not commands[c]["records"] for c in extra_ids),
        "additional_reference_edges": len(added),
        "withdrawn_a_held_fixed_except_named_relaxation": measure(retained_a),
        "wall_seconds": time.monotonic() - began,
        "peak_rss_bytes": runner.peak * 1024,
        "minimum_free_bytes": runner.minimum_free_bytes,
        "note": "Direct/ultimate rule buckets overlap and are not additive. Lexical edges are possible bindings, not resolved constant uses. Conditional generation guards are not literal source references. Relaxation counts preserve the cone and account for candidate referrers own surviving references; no proof validity is inferred.",
    }
    runner.admit(
        "export-class-c-ledger",
        out,
        128 * 1024**2,
        basis="bounded compressed ledger, summaries and readable report",
    )
    dump_gzip(
        out / "class-c-ledger.json.gz",
        {
            "inputs": {
                k: info[k]
                for k in [
                    "frozen_reference",
                    "frozen_reference_sha256",
                    "original_classification",
                    "original_classification_sha256",
                    "accepted_run",
                    "accepted_plan_sha256",
                    "accepted_gate_sha256",
                ]
            },
            "commands": ledger,
            "referrers": referrers,
        },
    )
    atomic(out / "summary.json", info)
    text = [
        f"# {project}: class C dependency explanation",
        "",
        f"Canonical class C: {len(C_all)} commands. Live: {len(C_live)}. Previously removed: {len(C_all & absent)}; those ledger rows are explicitly historical, not currently retained declarations.",
        "",
        info["note"],
        "",
        "Every C command and every actual surviving source referrer are listed in `class-c-ledger.json.gz`. Its `referrers` dictionary gives names, source ranges and why each command survives. Per-command edge indices resolve against the SHA-bound frozen graph, including exact source locations, `.ilean` vs lexical evidence and parser roles. Non-command guards have their own entries; conditional generated-family dependencies are labeled separately.",
        "",
        "| Direct surviving reason (overlapping) | C commands | C lines | C tokens |",
        "|---|---:|---:|---:|",
    ]
    for rule, v in info["direct_survival_rules"].items():
        text.append(
            f"| {rule} | {v['commands']} | {v['lines']} | {v['leanlean_tokens']} |"
        )
    text += [
        "",
        "## Relaxing one rule at a time",
        "",
        "All other policies, cone constants and the target gate stay fixed. Syntax/instance/ordinary relaxation first makes non-cone referrers eligible, then computes the removal fixpoint with their own reference edges. They are not simply assumed deleted. Any still-withdrawn A commands remain anchors except in the named withdrawn-A row. The proof-hint row assumes all parser-authorized B hint removals succeed; it is hypothetical, whereas the actual B search accepted zero. Unmapped-position, lexical and generation rows instead remove only the named conservative guard edges; those are analytic upper possibilities, not established safe edits. No cone-owning generated helper may be deleted: its cone constant remains mandatory. The optimistic anchor-vanish column is an additional upper bound, not the primary result.",
        "",
        "| Rule relaxed alone | Referrers made eligible | Live C → A | Lines | Tokens | If every rule anchor vanished (upper bound) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for v in relaxed:
        x = v["c_to_a"]
        text.append(
            f"| {v['rule']} | {v['newly_eligible_referrer_commands']} | {x['commands']} | {x['lines']} | {x['leanlean_tokens']} | {v['all_rule_anchors_vanish_upper_bound']['commands']} |"
        )
    text += [
        "",
        "## Top 20 surviving referrers by direct class C lines",
        "",
        "Distinct live C commands per referrer; lines count each target once. This measures direct graph support, not exclusive necessity. Resolved, lexical-possible and conditional-generated columns expose the evidence quality. Their target sets can overlap.",
        "",
        "| Referrer | Why survives | C commands | C lines | Resolved lines | Lexical-possible lines | Conditional-generated lines |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for x in top:
        text.append(
            f"| `{', '.join(x['names'])}` | {x['why_survives']} | {x['direct_class_c']['commands']} | {x['direct_class_c']['lines']} | {x['compiled_resolved_class_c']['lines']} | {x['lexical_possible_class_c']['lines']} | {x['conditional_generated_class_c']['lines']} |"
        )
    text += [
        "",
        "Full command IDs and ranges: `summary.json`. No source was changed and no Lean/Lake child was started by this analysis.",
        "",
    ]
    (out / "REPORT.md").write_text("\n".join(text))
    print(
        json.dumps(
            {
                k: info[k]
                for k in [
                    "project",
                    "canonical_c",
                    "live_c",
                    "additional_retention_command_producers",
                    "additional_reference_edges",
                    "wall_seconds",
                    "peak_rss_bytes",
                    "minimum_free_bytes",
                ]
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", required=True)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--references", type=Path, required=True)
    p.add_argument("--accepted-run", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    explain(a.project, a.baseline, a.references, a.accepted_run, a.out)
