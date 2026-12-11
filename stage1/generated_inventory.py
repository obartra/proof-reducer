"""PR G: exact source inventory, audited compiler-generated inventory.

The source-command map and policy are frozen before building. Unknown records
remain exact; a generated-looking source anchor is always a source declaration.
No build, kernel, axiom, or target-statement check is waived by this policy.
"""
from collections import Counter, defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import re

from .ilean import read as read_ilean

from .expected_inventory import digest, inventory

RULE = "source-exact-generated-audit-v1"
DEPENDENCY_RULE = "source-exact-generated-audit-v2"
RULES = {RULE, DEPENDENCY_RULE}
# Mathlib's Abel tactic calls mkAuxTheorem(kind? := `_abel); Lean's
# mkAuxDeclName numbers those compiler-owned children. As with `_simp`, only
# a unique mapped source parent qualifies, and an authored anchor wins first.
FAMILY = re.compile(
    r"(?:congr_simp|eq_def|eq_unfold|eq_\d+(?:_\d+)*|_?match_\d+(?:_\d+)*|_?proof(?:_\d+)*|"
    r"_simp_\d+(?:_\d+)*|_auxLemma(?:\.\d+)?|_closed_\d+|_lambda_\d+|"
    r"_abel_\d+(?:_\d+)*|_sunfold|_unary|_mutual|_unsafe_rec|_redArg)\Z")


def named_family(key, anchors):
    """Resolve public or module-private generated names to a source anchor.

    Lean prefixes module-local match proof copies with `_private.<module>.<num>`.
    That prefix is not a new source declaration or a new source owner.
    """
    if key in anchors:
        return None
    public = key
    if key and key[0] == "_private":
        marker = next((i for i, part in enumerate(key[1:], 1) if type(part) is int), None)
        if marker is not None:
            public = key[marker + 1:]
    # A private source command has a private anchor itself. Prefer that exact
    # ancestry before looking for a private copy of a public source command.
    parents = [(name[:n], name) for name in (key, public)
               for n in range(1, len(name))
               if name[:n] in anchors and len(anchors[name[:n]]) == 1
               and isinstance(name[n], str) and FAMILY.fullmatch(name[n])]
    if not parents:
        return None
    parent, name = max(parents, key=lambda item:len(item[0]))
    return dict(key=list(key), source_key=list(parent), command_id=anchors[parent][0],
                family=str(name[len(parent)]), private_copy=public != key)


def dependency_sources(artifacts):
    """Authenticate cached source anchors outside the root-package map.

    A copied generated range is not a source anchor: its selection must spell
    the declaration's name in the cached source. No elaboration is performed.
    """
    from .fastmap import Positions
    from .runtime import sha
    result, anchors = [], set()
    for spec in artifacts:
        paths = {k: Path(spec[k]) for k in ('source', 'ilean', 'olean')}
        if any(not p.is_file() or p.is_symlink() for p in paths.values()):
            raise ValueError('dependency anchor needs regular cached artifacts')
        bound = dict(module=spec['module'], **{k: str(p.resolve()) for k, p in paths.items()},
                     hashes={k: sha(p) for k, p in paths.items()})
        if 'hashes' in spec and bound['hashes'] != spec['hashes']:
            raise ValueError('dependency source anchor artifacts changed')
        data = paths['source'].read_bytes(); positions = Positions(data)
        info = read_ilean(paths['ilean'],spec['module'])
        if info.get('version') != 5 or info.get('module') != spec['module']:
            raise ValueError('dependency .ilean identity differs')
        names = []
        for name, loc in info.get('decls', {}).items():
            try:
                if len(loc) != 8:
                    continue
                start, end = positions.byte(*loc[4:6]), positions.byte(*loc[6:8])
                spelling = data[start:end].decode().strip('«»')
                if spelling and (name == spelling or name.endswith('.' + spelling)):
                    names.append(name); anchors.add(tuple(name.split('.')))
            except (ValueError, TypeError):
                continue
        bound['source_names'] = sorted(names)
        result.append(bound)
    return sorted(result, key=lambda x: x['module']), anchors


def prepare(baseline, selected, mapping, *, dependency_artifacts=None):
    by_name = defaultdict(set)
    for r in mapping["records"]:
        by_name[r["name"]].add(tuple(r["key"]))
    authored = defaultdict(set)
    for c in mapping["commands"]:
        for name in c["anchors"]:
            # Include anchors without a compiled occurrence, for generated
            # descendants whose private/auxiliary parent is not exported.
            keys = by_name.get(name) or {tuple(name.split("."))}
            for key in keys:
                authored[key].add(c["id"])
    dependencies = None
    if dependency_artifacts is not None:
        dependencies, external = dependency_sources(dependency_artifacts)
        for key in external:
            if key not in authored:
                authored[key].add(None)
    roots = {k: next(iter(ids)) for k, ids in authored.items() if len(ids) == 1}
    anchor_ids = {k: sorted(ids) for k, ids in authored.items()}
    generated = {}
    for r in mapping["records"]:
        key = tuple(r["key"])
        if key in authored:
            continue
        parents = [key[:n] for n in range(1, len(key)) if key[:n] in roots]
        if parents:
            parent = max(parents, key=len)
            # Frozen mapping agrees that this non-anchor record belongs to the
            # enclosing source command. This includes non-pattern families.
            if (r.get("command_id") == roots[parent] and
                    (roots[parent] is not None or
                     isinstance(key[len(parent)], str) and FAMILY.fullmatch(key[len(parent)]))):
                generated[key] = dict(key=list(key), source_key=list(parent),
                                      command_id=roots[parent], family=str(key[len(parent)]))
        if key not in generated:
            info = named_family(key, anchor_ids)
            if info is not None:
                generated[key] = info
    result = dict(schema=1, rule=DEPENDENCY_RULE if dependencies is not None else RULE, baseline_sha256=digest(baseline),
                edits_sha256=digest([asdict(e) for e in selected]), mapping_sha256=digest(mapping),
                source_anchors=[dict(key=list(k), command_ids=sorted(v))
                                for k, v in sorted(authored.items(), key=lambda x: repr(x[0]))],
                generated=[generated[k] for k in sorted(generated, key=repr)],
                policy="source and unknown inventory exact; generated appearances, disappearances, owner and kind changes audited, including retained source owners")
    if dependencies is not None:
        result['dependency_artifacts'] = dependencies
    return result


def check(baseline, candidate, selected, expected):
    if (expected.get("rule") not in RULES or expected.get("schema") != 1
            or expected["baseline_sha256"] != digest(baseline)
            or expected["edits_sha256"] != digest([asdict(e) for e in selected])):
        raise ValueError("generated audit inventory input binding differs")
    if 'dependency_artifacts' in expected:
        if dependency_sources(expected['dependency_artifacts'])[0] != expected['dependency_artifacts']:
            raise ValueError('dependency source anchors changed')
    before, after = inventory(baseline), inventory(candidate)
    whole = {e.module for e in selected if e.whole}
    gone = {key for e in selected if not e.whole for key in e.keys}
    anchors = {tuple(x["key"]): x["command_ids"] for x in expected["source_anchors"]}
    known = {tuple(x["key"]): x for x in expected["generated"]}
    def helper(key):
        if key in anchors:
            return None
        if key in known:
            return known[key]
        return named_family(key, anchors)
    wanted_modules = set(before) - whole
    if set(after) != wanted_modules:
        raise ValueError("candidate compiled inventory has unexpected modules")
    differences, changes = {}, []
    for module in sorted(wanted_modules):
        wanted = {k: v for k, v in before[module].items() if k not in gone and helper(k) is None}
        actual = {k: v for k, v in after[module].items() if helper(k) is None}
        if wanted != actual:
            differences[module] = dict(missing=sorted(repr(k) for k in wanted.keys() - actual.keys()),
                extra=sorted(repr(k) for k in actual.keys() - wanted.keys()),
                changed=sorted(repr(k) for k in wanted.keys() & actual.keys() if wanted[k] != actual[k]))
        for key in sorted(before[module].keys() | after[module].keys(), key=repr):
            info = helper(key)
            if info is None:
                continue
            old, new = before[module].get(key), after[module].get(key)
            kinds = (["appearance"] if old is None else ["disappearance"] if new is None else
                     (["owner_change"] if old[0] != new[0] else []) +
                     (["kind_change"] if old[1] != new[1] else []))
            for kind in kinds:
                changes.append(dict(module=module, **info, kind=kind,
                                    before=list(old) if old is not None else None,
                                    after=list(new) if new is not None else None))
    if differences:
        raise ValueError("candidate source/unknown inventory differs from plan: " + repr(differences))
    return dict(schema=1, rule=expected['rule'], passed=True, expected_sha256=digest(expected),
                candidate_sha256=digest(candidate), generated_changes=changes,
                change_counts=dict(Counter(x["kind"] for x in changes)),
                family_counts=dict(Counter(x["family"] for x in changes)),
                records_before=sum(map(len, before.values())), records_after=sum(map(len, after.values())))
