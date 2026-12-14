"""Finite, pre-build allowances for generated families of deleted source owners.

No wildcard is applied to the candidate inventory. Every allowed key and module
occurrence comes from the immutable compiled baseline and source-command map.
"""

from collections import defaultdict
from dataclasses import asdict
import hashlib
import gzip
import json
from pathlib import Path
import re


RULE = "expected-generated-inventory-v1"
GENERATED = re.compile(
    r"(?:congr_simp|eq_def|eq_unfold|eq_\d+|_?match_\d+|_?proof(?:_\d+)?|"
    r"_simp_\d+|_auxLemma(?:\.\d+)?|_closed_\d+|_lambda_\d+|"
    r"_sunfold|_unary|_mutual|_unsafe_rec|_redArg)\Z"
)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def inventory(rows):
    result = {}
    for row in rows:
        module = row["module"]
        if module in result:
            raise ValueError("duplicate inventory module")
        result[module] = {}
        for decl in row["declarations"]:
            key = tuple(decl["key"])
            if key in result[module]:
                raise ValueError("duplicate inventory declaration")
            result[module][key] = (decl.get("canonical_module", module), decl.get("theorem"))
    return result


def prepare(baseline, selected, mapping):
    """Compute an exact finite allowance from frozen data BEFORE any build.

    A source-authored declaration never becomes an optional generated helper,
    even if its name looks generated. Unknown families remain exact-plan only.
    """
    before = inventory(baseline)
    whole = {e.module for e in selected if e.whole}
    selected_spans = {(e.module, e.start, e.end) for e in selected if not e.whole}
    commands = {c["id"]: c for c in mapping["commands"]}
    deleted = {cid for cid, c in commands.items() if any(
        alias in whole or (alias, c["start"], c["end"]) in selected_spans
        for alias in c["aliases"])}
    by_name = defaultdict(set)
    records = defaultdict(list)
    for record in mapping["records"]:
        key = tuple(record["key"])
        by_name[record["name"]].add(key)
        records[key].append(record)
    authored = defaultdict(set)
    for cid, c in commands.items():
        for name in c["anchors"]:
            for key in by_name[name]:
                authored[key].add(cid)
    roots = {}
    for key, owners in authored.items():
        if len(owners) == 1 and next(iter(owners)) in deleted:
            roots[key] = next(iter(owners))
    families = []
    for key, occurrences in records.items():
        # A separate source command, including an explicit foo.eq_1, is never
        # covered by the name of its parent. Its own exact edit is required.
        candidates = [key[:n] for n in range(1, len(key)) if key[:n] in roots
                      and isinstance(key[n], str) and GENERATED.fullmatch(key[n])]
        if not candidates:
            continue
        root = max(candidates, key=len)
        cid = roots[root]
        if key in authored and authored[key] != {cid}:
            continue
        if any(r.get("in_cone") or r.get("command_id") not in (None, cid)
               for r in occurrences):
            continue
        modules = sorted(m for m in before if key in before[m])
        if not modules:
            raise ValueError("mapped helper is absent from baseline inventory")
        families.append(dict(key=list(key), source_key=list(root), command_id=cid,
                             modules=modules, reason="generated family of a deleted source declaration"))
    return dict(schema=1, rule=RULE, baseline_sha256=digest(baseline),
                edits_sha256=digest([asdict(e) for e in selected]),
                mapping_sha256=digest(mapping), deleted_command_ids=sorted(deleted),
                helpers=sorted(families, key=lambda x: repr(x["key"])),
                allowed_changes="existing copies may disappear; canonical owner may move to an existing surviving copy; no new key or occurrence")


def check(baseline, candidate, selected, expected):
    """Exact planned removals plus only the finite precomputed helper changes."""
    if (expected.get("rule") != RULE or expected.get("schema") != 1
            or expected["baseline_sha256"] != digest(baseline)
            or expected["edits_sha256"] != digest([asdict(e) for e in selected])):
        raise ValueError("expected generated inventory input binding differs")
    before, after = inventory(baseline), inventory(candidate)
    whole = {e.module for e in selected if e.whole}
    gone = {key for e in selected if not e.whole for key in e.keys}
    helpers = {tuple(h["key"]): h for h in expected["helpers"]}
    wanted_modules = set(before) - whole
    if set(after) != wanted_modules:
        raise ValueError("candidate compiled inventory has unexpected modules")
    differences, removals, moves = {}, [], []
    for module in sorted(wanted_modules):
        wanted = {k: v for k, v in before[module].items() if k not in gone and k not in helpers}
        actual = {k: v for k, v in after[module].items() if k not in helpers}
        if actual != wanted:
            differences[module] = dict(missing=sorted((repr(k) for k in wanted.keys() - actual.keys())),
                                       extra=sorted((repr(k) for k in actual.keys() - wanted.keys())),
                                       changed=sorted(repr(k) for k in wanted.keys() & actual.keys() if wanted[k] != actual[k]))
        for key in helpers:
            old, new = before[module].get(key), after[module].get(key)
            if new is not None:
                if old is None or module not in helpers[key]["modules"] or old[1] != new[1]:
                    raise ValueError("unexpected generated-helper occurrence or kind")
                copies = {m for m in wanted_modules if key in after[m]}
                owners = {after[m][key][0] for m in copies}
                if len(owners) != 1 or new[0] not in copies:
                    raise ValueError("generated-helper owner is not a surviving copy")
                if old[0] != new[0]:
                    moves.append(dict(module=module, key=list(key), before=old[0], after=new[0]))
            elif old is not None:
                removals.append(dict(module=module, key=list(key), canonical_module=old[0]))
    if differences:
        raise ValueError("candidate compiled inventory differs outside expected generated changes: " + repr(differences))
    return dict(schema=1, rule=RULE, passed=True, expected_sha256=digest(expected),
                candidate_sha256=digest(candidate), removed_helper_copies=removals,
                canonical_owner_changes=moves,
                records_before=sum(map(len, before.values())),
                records_after=sum(map(len, after.values())))


def load_publication(previous, baseline, selected, plan):
    """Recompute an accepted allowance; a stored success is never sufficient."""
    from .runtime import sha
    binding = plan["expected_generated_inventory"]
    mapping_path = Path(binding["mapping_path"])
    if sha(mapping_path) != plan["original_classification_sha256"]:
        raise ValueError("accepted generated inventory mapping changed")
    with gzip.open(mapping_path, "rt") as stream:
        mapping = json.load(stream)
    paths = {}
    for kind in ("expected", "actual", "check"):
        path = previous / "evidence" / binding[kind]["path"]
        if (path.is_symlink() or not path.resolve().is_relative_to((previous / "evidence").resolve())
                or sha(path) != binding[kind]["sha256"]):
            raise ValueError("accepted generated inventory evidence changed")
        paths[kind] = path
    expected = json.loads(paths["expected"].read_text())
    from . import generated_inventory
    audit = expected.get("rule") in generated_inventory.RULES
    prepare_policy = generated_inventory.prepare if audit else prepare
    check_policy = generated_inventory.check if audit else check
    kwargs = ({'dependency_artifacts': expected['dependency_artifacts']}
              if audit and 'dependency_artifacts' in expected else {})
    if audit:
        kwargs['owner_policy'] = 'removed_source_owners' in expected
    if expected != prepare_policy(baseline, selected, mapping, **kwargs):
        raise ValueError("accepted generated allowance differs from frozen source owners")
    with gzip.open(paths["actual"], "rt") as stream:
        actual = json.load(stream)
    stored_check = json.loads(paths["check"].read_text())
    recomputed_check = check_policy(baseline, actual, selected, expected)
    # Historical receipts bind every original inventory field. A new derived
    # list of planned keys does not retroactively grant the new body gate.
    if audit:
        for derived in ("planned_removed_keys", "retained_helpers", "retained_helper_modules", "removed_source_owners", "reference_modules", "actually_removed_keys"):
            if derived not in stored_check:
                recomputed_check.pop(derived, None)
    if stored_check != recomputed_check:
        raise ValueError("accepted generated inventory result changed")
    return actual
