"""Explain conservative retention using the *completed* plan, not source guesses."""

from collections import Counter, defaultdict
import json
from pathlib import Path

from .core import Edit, ORDINARY, shared_declaration_keys
from .runtime import sha


BUCKETS = ("removed", "instance", "decorated_or_attribute_referenced",
           "syntax_scoped_initialize", "generated_family_or_ownership_mismatch",
           "whole_module_import_rule", "other")
PROBE_ORDER = tuple(b for b in BUCKETS if b not in {"removed", "instance"}) + ("instance",)


def disjoint_output(out, inputs):
    out = out.resolve()
    for path in inputs:
        path = path.resolve()
        if out == path or out.is_relative_to(path) or path.is_relative_to(out):
            raise ValueError("output and retained inputs must be disjoint")
    return out


def affected_counts(index, modules):
    """Count local rebuild dependents, avoiding target-distance ties via hubs."""
    reverse = defaultdict(set)
    for row in index:
        for dependency in row["imports"]:
            reverse[dependency].add(row["module"])
    result = {}
    for module in modules:
        seen, pending = set(), [module]
        while pending:
            item = pending.pop()
            if item in seen:
                continue
            seen.add(item)
            pending.extend(reverse[item] - seen)
        result[module] = len(seen)
    return result


def retained_commands(previous, identity, versions):
    """Reuse successful inventories only for the identical verified input/helper.

    These are planning data, never proof evidence. Bind each artifact to its
    successful command receipt, setup module and original source path. The final
    compiled-inventory and validity gates remain mandatory for every edit.
    """
    if json.loads((previous / "identity.json").read_text()) != identity:
        raise ValueError("source inventory identity differs")
    gate = json.loads((previous / "evidence/baseline.json").read_text())
    if not gate.get("passed") or any(gate["versions"].get(k) != versions.get(k) for k in
            ("native_helper_sha256", "leanlean_counter_sha256", "lean", "pin")):
        raise ValueError("source inventory compiler/helper differs")
    evidence = (previous / "evidence").resolve()
    commands, references = {}, {}
    for path in sorted(evidence.glob("*-commands.json")):
        row = json.loads(path.read_text())
        if (not isinstance(row, dict) or row.get("step") != "commands" or row.get("exit_code") != 0
                or row.get("stopped") is not None):
            continue
        argv = row["argv"]
        if "commands" not in argv:
            continue
        pos = argv.index("commands")
        source, module, setup, artifact = argv[pos + 1:pos + 5]
        setup, artifact = evidence / Path(setup).name, evidence / Path(artifact).name
        if setup.is_symlink() or artifact.is_symlink():
            raise ValueError("symlinked inventory evidence")
        if json.loads(setup.read_text())["name"] != module:
            raise ValueError("inventory setup module differs")
        # Source bytes are checked by load_retained/manifest before use; the
        # module's source path is independently resolved by Lake discovery.
        commands[module] = json.loads(artifact.read_text())
        references[module] = {"artifact": str(artifact), "sha256": sha(artifact),
                              "receipt": str(path), "receipt_sha256": sha(path),
                              "source": source}
    return commands, references


def command_reason(cmd, raw, references):
    kind = cmd["kind"].rsplit(".", 1)[-1]
    if kind == "instance":
        return "instance", "instance registration retained by the conservative planner"
    if "@[" in raw or any(".".join(map(str, key[i:])) in references
                           for key in cmd["keys"] for i in range(len(key))):
        return "decorated_or_attribute_referenced", "decorated command or attribute/export reference"
    if any(word in kind.lower() for word in ("syntax", "scoped", "initialize", "notation", "macro")):
        return "syntax_scoped_initialize", cmd["kind"]
    if cmd["kind"] not in ORDINARY:
        return "other", "unrecognized command kind: " + cmd["kind"]
    return "other", "ordinary command retained by bounded plan or restored after a failed trial"


def account(index, cone, commands, sources, selected=(), reasons=None, *, global_families=False,
            actual_index=None):
    """Partition declaration *records*, including repeated compiled copies.

    Module-level ownership checks precede syntax checks in the real planner.
    Do not infer instances/attributes in modules it never inventoried. Empty
    imported modules can be protected without retaining any declaration.
    """
    live = {tuple(k) for k in cone}
    removed = {(e.module, k) for e in selected for k in e.keys}
    if global_families:
        gone = {k for e in selected for k in e.keys}
        removed = {(r["module"], tuple(d["key"])) for r in index for d in r["declarations"]
                   if tuple(d["key"]) in gone}
    if actual_index is not None:
        present = {(r["module"], tuple(d["key"])) for r in actual_index for d in r["declarations"]}
        removed = {(r["module"], tuple(d["key"])) for r in index for d in r["declarations"]
                   if (r["module"], tuple(d["key"])) not in present}
    shared = shared_declaration_keys(index)
    reasons = reasons or {}
    references = {n.removeprefix("_root_.") for entries in commands.values() for c in entries
                  if c["kind"].rsplit(".", 1)[-1] in {"attribute", "export"} for n in c["idents"]}
    records, all_keys, cone_keys = [], set(), set()
    closure_count = cone_count = 0
    for row in index:
        module = row["module"]
        own = {tuple(d["key"]) for d in row["declarations"]}
        inventory = commands.get(module)
        assigned = [tuple(k) for c in inventory or [] for k in c["keys"]]
        agrees = set(assigned) == own and len(assigned) == len(own)
        lookup = {tuple(k): c for c in inventory or [] for k in c["keys"]}
        for decl in row["declarations"]:
            key = tuple(decl["key"])
            all_keys.add(key)
            closure_count += 1
            if key in live:
                cone_count += 1
                cone_keys.add(key)
                continue
            if (module, key) in removed:
                bucket, why = "removed", "outside target cone; deletion passed the unchanged gate"
            elif key in shared:
                bucket, why = "generated_family_or_ownership_mismatch", "shared generated declaration across compiled modules"
            elif inventory is None:
                bucket, why = "other", reasons.get(module, "source inventory not performed")
            elif not agrees:
                bucket, why = "generated_family_or_ownership_mismatch", "module source inventory and compiled ownership disagree"
            else:
                cmd = lookup[key]
                if any(tuple(k) in live or tuple(k) in shared for k in cmd["keys"]):
                    bucket, why = "generated_family_or_ownership_mismatch", "same source command owns a retained cone/shared declaration"
                else:
                    bucket, why = command_reason(cmd, sources[module][cmd["start"]:cmd["end"]].decode(), references)
            records.append({"module": module, "key": list(key), "name": decl.get("name", ".".join(map(str, key))),
                            "bucket": bucket, "reason": why})
    buckets = {}
    for bucket in BUCKETS:
        entries = [r for r in records if r["bucket"] == bucket]
        buckets[bucket] = {"count": len(entries), "examples": entries[:10],
                           "reasons": dict(Counter(r["reason"] for r in entries))}
    kept = len(records) - buckets["removed"]["count"]
    return {"unit": "root-package compiled declaration records (module, Lean name); repeated copies counted",
            "closure_declarations": closure_count, "target_cone_declarations": cone_count,
            "closure_unique_keys": len(all_keys), "target_cone_unique_keys": len(cone_keys),
            "dependency_inclusive_cone_keys": len(live), "outside_cone": len(records),
            "outside_cone_kept": kept, "outside_cone_kept_fraction": kept / closure_count if closure_count else 0,
            "buckets": buckets, "records": records,
            "whole_module_rule_note": "Protects imported files, including empty files; does not itself protect declaration spans."}


def probe_plan(index, cone, commands, sources, accounting, fixed=(), per_bucket=4, max_affected=None):
    """Opt-in trials, using compiled families rather than guessed renamed keys.

    Re-elaboration can rename generated auxiliaries. A unique longest named
    ancestor assigns the original compiled family to a command for a *probe*.
    Ambiguous/orphan/overlapping spans and shared owners remain ineligible. A
    subsequent exact compiled inventory check must confirm the proposed set.
    """
    live = {tuple(k) for k in cone}
    shared = shared_declaration_keys(index)
    fixed_keys = {(e.module, k) for e in fixed for k in e.keys}
    why = {(r["module"], tuple(r["key"])): r["bucket"] for r in accounting["records"]}
    result, skipped = {b: [] for b in PROBE_ORDER}, Counter()
    affected = affected_counts(index, commands)
    for row in index:
        module = row["module"]
        inventory = commands.get(module, [])
        own = {tuple(d["key"]) for d in row["declarations"]}
        outside = own - live
        if not inventory:
            skipped["source inventory not available"] += len(outside)
            continue
        if max_affected is not None and affected[module] > max_affected:
            skipped["affected-module budget exceeded"] += len(outside)
            continue
        assigned = defaultdict(set)
        for i, cmd in enumerate(inventory):
            for k in cmd["keys"]:
                assigned[tuple(k)].add(i)
        families = defaultdict(set)
        ambiguous = set()
        for key in own:
            matches = [(len(k), ids) for k, ids in assigned.items() if key[:len(k)] == k]
            if not matches:
                if key not in live:
                    skipped["compiled key has no source-command ancestor"] += 1
                continue
            ids = max(matches, key=lambda x: x[0])[1]
            if len(ids) != 1:
                ambiguous.update(ids)
                continue
            families[next(iter(ids))].add(key)
        for i, keys in families.items():
            cmd = inventory[i]
            if i in ambiguous or keys & (live | shared) or any((module, k) in fixed_keys for k in keys):
                continue
            start, end = cmd["start"], cmd["end"]
            if not 0 <= start < end <= len(sources[module]) or any(
                    j != i and max(start, c["start"]) < min(end, c["end"]) for j, c in enumerate(inventory)):
                skipped["ambiguous or overlapping command span"] += len(keys)
                continue
            # Unmatched elaborated keys can denote a different expansion. Only
            # allow renamed descendants of an original compiled family root.
            if any(not any(tuple(k)[:len(root)] == root for root in keys)
                   for k in cmd["keys"] if tuple(k) not in own):
                skipped["unmatched elaborated command key"] += len(keys)
                continue
            buckets = {why.get((module, k), "other") for k in keys}
            bucket = next((b for b in reversed(PROBE_ORDER) if b in buckets), "other")
            # Instance commands remain last even if an earlier module-wide
            # ownership mismatch is their primary accounting reason.
            if cmd["kind"].rsplit(".", 1)[-1] == "instance":
                bucket = "instance"
            result[bucket].append(Edit(module, start, end, tuple(sorted(keys, key=repr))))
    eligible = {b: len(v) for b, v in result.items()}
    result = {b: sorted(v, key=lambda e: (affected[e.module], len(e.keys), e.module, e.start))[:per_bucket]
              for b, v in result.items()}
    return result, {"eligible_commands": eligible, "selected_commands": {b: len(v) for b, v in result.items()},
                    "ineligible_declarations": dict(skipped), "per_bucket_limit": per_bucket,
                    "order": list(PROBE_ORDER), "max_affected_modules": max_affected,
                    "affected_modules": affected}
