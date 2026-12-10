"""A bounded source-closed fallback after a recorded all-A space refusal."""

from collections import defaultdict
import json

from .references import closed_removals
from .runtime import sha
from .sweep import leaves_first


def validate_refusal(previous, identity, reference_sha, prior_plan, count):
    checkpoint = json.loads((previous / "checkpoint.json").read_text())
    result = json.loads((previous / "reference-results.json").read_text())
    plan = json.loads((previous / "plan.json").read_text())
    phase = result["phases"]["A"]
    if (
        not checkpoint["complete"]
        or (previous / "received-signal.json").exists()
        or json.loads((previous / "identity.json").read_text()) != identity
        or json.loads((previous / "reference-input.json").read_text())["sha256"] != reference_sha
        or phase["proposed_commands"] != count
        or phase["accepted_commands"]
        or not phase.get("reason", "").startswith("refused build")
        or plan["edits"] != prior_plan["edits"]
        or plan.get("hint_edits", []) != prior_plan.get("hint_edits", [])
    ):
        raise ValueError("space fallback requires a completed unchanged all-A space refusal")
    return {
        "previous": str(previous.resolve()),
        "reference_sha256": reference_sha,
        "failure_sha256": sha(previous / "reference-results.json"),
        "prior_plan_sha256": sha(previous / "plan.json"),
        "reason": phase["reason"],
    }


def nonhint_survivors(edges, producers, removed):
    blocked = defaultdict(list)
    for i, edge in enumerate(edges):
        if edge["producer"] in producers and edge["consumer"] not in removed and not edge["strippable"]:
            blocked[edge["producer"]].append(i)
    return dict(blocked)


def bounded_prefix(index, edits, ids, edges, root, paths, growth, module_limit,
                   affected_limit, runner=None):
    """Count prospective rewrites, never allocated bytes or deletion savings.

    Taking an importing-leaf prefix is only a proposal. Restored callers close
    their dependencies, and every accepted selection still needs the full gate.
    """
    universe = {ids[e] for e in edits}
    relevant = [e for e in edges if e["producer"] in universe]
    reverse = defaultdict(set)
    for row in index:
        for imported in row["imports"]:
            reverse[imported].add(row["module"])
    aliases = defaultdict(set)
    for module, path in paths.items():
        aliases[path].add(module)
    footprints = {}
    for row in index:
        module = row["module"]
        files = set()
        for folder in ("lib/lean", "ir"):
            stem = root / ".lake/build" / folder / module.replace(".", "/")
            files.update(p for p in stem.parent.glob(stem.name + ".*") if p.is_file())
        if any(p.is_symlink() for p in files):
            raise ValueError("prospective root artifact is a symlink")
        required = [root / ".lake/build/lib/lean" / (module.replace(".", "/") + ".olean"),
                    root / ".lake/build/ir" / (module.replace(".", "/") + ".setup.json")]
        footprints[module] = sum(p.stat().st_size for p in files) if all(p in files for p in required) else None
    groups = leaves_first(index, edits)
    requested, best, best_row, missing = set(), [], None, []
    for number, group in enumerate(groups[:module_limit], 1):
        if runner:
            runner.check(root)
        requested.update(ids[e] for e in group)
        closed = closed_removals(requested, universe, relevant)
        chosen = [e for e in edits if ids[e] in closed]
        changed_paths = {paths[e.module] for e in chosen}
        affected = {m for path in changed_paths for m in aliases[path]}
        pending = list(affected)
        while pending:
            for module in reverse[pending.pop()] - affected:
                affected.add(module)
                pending.append(module)
        missing = sorted(m for m in affected if footprints[m] is None)
        if missing:
            break
        logical = sum(footprints[m] for m in affected) + sum(p.stat().st_size for p in changed_paths)
        need = logical * 5 // 4 + 64 * 1024**2 + len(affected) * 65536
        if need > growth or len(affected) > affected_limit:
            break
        if chosen:
            best = chosen
            best_row = dict(prefix_modules=number, selected_commands=len(chosen),
                            directly_edited_modules=len({e.module for e in chosen}),
                            affected_modules_upper_bound=len(affected),
                            existing_artifact_and_source_logical_bytes=logical,
                            prospective_growth_bytes=need)
    return best, dict(selection=best_row, original_commands=len(edits),
                     growth_allowance_bytes=growth, module_limit=module_limit,
                     affected_module_limit=affected_limit,
                     missing_budget_basis_modules=missing,
                     basis="existing affected artifact/source logical bytes +25%, 64 KiB/module and 64 MiB fixed metadata; not allocated size or physical occupancy",
                     source_dependencies_closed=True)
