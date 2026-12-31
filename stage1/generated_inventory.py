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

class UnexplainedChanges(ValueError):
    """Compiled declarations that changed without a planned reason, by module."""
    def __init__(self, differences, keys):
        super().__init__("candidate source/unknown inventory differs from plan: " + repr(differences))
        self.keys = keys


RULE = "source-exact-generated-audit-v1"
DEPENDENCY_RULE = "source-exact-generated-audit-v2"
RULES = {RULE, DEPENDENCY_RULE}
# Mathlib's Abel tactic calls mkAuxTheorem(kind? := `_abel); Lean's
# mkAuxDeclName numbers those compiler-owned children. As with `_simp`, only
# a unique mapped source parent qualifies, and an authored anchor wins first.
FAMILY = re.compile(
    r"(?:congr_simp|eq_def|eq_unfold|eq_\d+(?:_\d+)*|_?match_\d+(?:_\d+)*|_?proof(?:_\d+)*|"
    r"_simp_\d+(?:_\d+)*|_auxLemma(?:\.\d+)?|_closed_\d+|_lambda_\d+|"
    r"_abel_\d+(?:_\d+)*|_sparseCasesOn_\d+(?:_\d+)*|_sunfold|_unary|_mutual|_unsafe_rec|_redArg)\Z")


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


def nested_equation(key, anchors):
    """Resolve an equation lemma of a function that Lean generated for a type.

    Lean creates these lemmas only when a proof first needs them. Removing one
    proof can make another create its own, such as `Foo.ctorIdx.eq_1` for the
    structure `Foo`. named_family covers `Foo.eq_1`, one level up. The identity
    audit still requires Lean's kernel to check that the helper is a proposition.
    """
    if key in anchors or not isinstance(key[-1], str) or not DEPENDENCY_FAMILY.fullmatch(key[-1]):
        return None
    parent = next((key[:n] for n in range(len(key) - 1, 0, -1) if key[:n] in anchors), None)
    if parent is None:
        return None
    return dict(key=list(key), source_key=list(parent), command_id=anchors[parent][0],
                family=str(key[-1]), private_copy=False)


SPLITTER = re.compile(r"_sparseCasesOn_\d+")
SPLITTER_PART = re.compile(r"splitter|_sparseCasesOn_\d+(?:_\d+)*")
MATCHER_EQUATION = re.compile(r"(?:congr_)?eq_\d+")


def private_splitter(key, source_key, module):
    """Recognize the matcher splitter that one module keeps for itself, or a part of one.

    Unfolding a definition by cases makes Lean store a splitter for its matcher,
    under the private prefix of the module that unfolded it. The definition can
    be in another module. Removing a proof can remove a splitter while its
    definition stays, or move the splitter to the next module that needs it.
    """
    key, parent = tuple(key), tuple(source_key)
    prefix = ('_private', *module.split('.'), 0)
    if key[:len(prefix)] != prefix or type(key[len(prefix)-1]) is not int:
        return False
    public = key[len(prefix):]
    if parent[:1] == ('_private',):
        marker = next((i for i, part in enumerate(parent) if type(part) is int), None)
        parent = parent[marker+1:] if marker is not None else ()
    tail = public[len(parent):]
    return bool(parent and public[:len(parent)] == parent and len(tail) in (2, 3)
                and all(isinstance(part, str) for part in tail)
                and re.fullmatch(r"match_\d+(?:_\d+)*", tail[0])
                and (tail[1] == 'splitter' if len(tail) == 2 else
                     (tail[1] == 'splitter' or MATCHER_EQUATION.fullmatch(tail[1])) and SPLITTER.fullmatch(tail[2])))


HELPER_PART = re.compile(r"_?match_\d+(?:_\d+)*|splitter|(?:congr_)?eq_\d+(?:_\d+)*|eq_def|eq_unfold|congr_simp|"
                          r"hcongr_\d+|_sparseCasesOn_\d+(?:_\d+)*|else_eq|_arg_pusher|_unary|_mutual|"
                          r"(?:mutual_)?induct(?:_unfolding)?|fun_cases(?:_unfolding)?")


def public_name(key):
    """A compiled name without the prefix that makes it private to a module."""
    marker = next((i for i, part in enumerate(key) if type(part) is int), None) if key[:1] == ('_private',) else None
    return key if marker is None else key[marker + 1:]


def hidden_helper(key, module):
    """Split the name of a helper that a module made for a definition.

    Unfolding `List.lookup` stores `List.lookup.eq_1` in the module that did it.
    Every part after the definition's name must be one that Lean generates. The
    name alone proves nothing: Lean must find the definition and confirm that only proofs refer to the helper.
    """
    # The prefix can be this module's, or that of the definition's own module.
    # Lean looks for the definition under its public name and as a private one.
    public = public_name(tuple(key))
    if not all(isinstance(part, str) and part and '.' not in part for part in public):
        return None
    first = next((i for i, part in enumerate(public) if HELPER_PART.fullmatch(part)), 0)
    if not first or not all(HELPER_PART.fullmatch(part) for part in public[first:]):
        return None
    return public[:first], public[first]


def own_private(key, module):
    """If a name is private to this module, no other module can hold it."""
    prefix = ('_private', *module.split('.'), 0)
    return tuple(key[:len(prefix)]) == prefix and type(key[len(prefix)-1]) is int


DEPENDENCY_FAMILY = re.compile(r"congr_simp|eq_def|eq_unfold|eq_\d+")


def dependency_helper(key, module):
    """Split a compiled helper's name into its dependency parent and family.

    A module keeps equation lemmas for an imported definition under its own
    private prefix. Another module's prefix never qualifies.
    """
    key = tuple(key)
    prefix = ('_private', *module.split('.'), 0)
    private = key[:1] == ('_private',)
    if private:
        if key[:len(prefix)] != prefix or type(key[len(prefix)-1]) is not int:
            return None
        key = key[len(prefix):]
    if (len(key) < 2 or not all(isinstance(k, str) and k and '.' not in k for k in key)
            or not DEPENDENCY_FAMILY.fullmatch(key[-1]) or private and key[-1] == 'congr_simp'):
        return None
    return key[:-1], key[-1]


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
                if spelling and (spelling == '_root_.' + name if spelling.startswith('_root_.')
                                 else name == spelling or name.endswith('.' + spelling)):
                    names.append(name); anchors.add(tuple(name.split('.')))
            except (ValueError, TypeError):
                continue
        bound['source_names'] = sorted(names)
        result.append(bound)
    return sorted(result, key=lambda x: x['module']), anchors


def prepare(baseline, selected, mapping, *, dependency_artifacts=None, owner_policy=True):
    # An output-only import aggregator has no baseline artifact or declarations.
    # Its provenance is explicit, never inferred from a missing file/name.
    for row in baseline:
        if row.get('candidate_only') and row['declarations']:
            raise ValueError('candidate-only module cannot contain baseline declarations')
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
    if owner_policy:
        # Authority needs a compiled source anchor AND the compiled helper's
        # resolved source command. A family spelling alone never qualifies.
        commands = {c['id']: c for c in mapping['commands']}
        witnesses = []
        compiled = {tuple(d['key']): d for row in baseline for d in row['declarations']}
        # Another module can declare the same name on its own. Prefer the copy
        # in the module that the frozen source mapping names.
        here = {(row['module'], tuple(d['key'])): d for row in baseline for d in row['declarations']}
        for record in mapping['records']:
            key = tuple(record['key']); info = generated.get(key)
            if info is None:
                continue
            parent = tuple(info['source_key']); cid = roots.get(parent)
            if cid is None:
                continue
            c = commands[cid]
            if (parent not in compiled or roots.get(parent) != cid or info['command_id'] != cid
                    or (key[:len(parent)] != parent and not info.get('private_copy')) or len(key) <= len(parent)
                    or c.get('invalid_metadata') or not c.get('source_sha256')):
                continue
            owner = here.get((c['module'], parent), compiled[parent]).get('canonical_module', c['module'])
            helper_owner = here.get((record['module'], key), compiled[key]).get('canonical_module', record['module'])
            if owner != helper_owner or owner not in c['aliases']:
                continue
            witnesses.append(dict(key=list(key), source_key=list(parent), command_id=cid,
                module=owner, path=c['path'], start=c['start'], end=c['end'],
                aliases=c['aliases'], source_sha256=c['source_sha256'],
                private_resolution=bool(info.get('private_copy') and key[:len(parent)] != parent)))
        unique = {}
        for witness in witnesses:
            key = tuple(witness['key'])
            if key in unique and unique[key] != witness:
                raise ValueError('ambiguous compiled source-command owner witness')
            unique[key] = witness
        result['removed_source_owners'] = [unique[k] for k in sorted(unique, key=repr)]
    if dependencies is not None:
        result['dependency_artifacts'] = dependencies
    return result


def separate_modules(before):
    """Pairs of modules that declare the same name on their own.

    Lean can't import both, for example a Comparator challenge and its solution.
    A change to a name in one of them says nothing about the other.
    """
    owners = defaultdict(lambda: defaultdict(set))
    for module, declarations in before.items():
        for key, (owner, _) in declarations.items():
            owners[key][owner].add(module)
    result = defaultdict(set)
    for groups in owners.values():
        if len(groups) > 1:
            for owner, modules in groups.items():
                others = set().union(*(m for o, m in groups.items() if o != owner))
                for module in modules:
                    result[module] |= others
    return result


def check(baseline, candidate, selected, expected):
    if (expected.get("rule") not in RULES or expected.get("schema") != 1
            or expected["baseline_sha256"] != digest(baseline)
            or expected["edits_sha256"] != digest([asdict(e) for e in selected])):
        raise ValueError("generated audit inventory input binding differs")
    if 'dependency_artifacts' in expected:
        if dependency_sources(expected['dependency_artifacts'])[0] != expected['dependency_artifacts']:
            raise ValueError('dependency source anchors changed')
    external = {}
    for item in expected.get('dependency_disappearances', []):
        parent = item['source_key']
        if (dependency_helper(item['key'], item['module']) != (tuple(parent), item['family']) or not any(
                spec['module'] == item['dependency_module'] and
                '.'.join(parent) in spec['source_names']
                for spec in expected['dependency_artifacts'])):
            raise ValueError('dependency helper parent mismatch')
        external[item['module'], tuple(item['key'])] = item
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
        info = named_family(key, anchors)
        if info is None and key in theorems:
            info = nested_equation(key, anchors)
        return info
    # Equation lemmas are theorems in every module, before and after the change.
    kinds_of = defaultdict(set)
    for declarations in (*before.values(), *after.values()):
        for key, (_, theorem) in declarations.items():
            kinds_of[key].add(theorem is True)
    theorems = {key for key, flags in kinds_of.items() if flags == {True}}
    # Without a list of the names that the project wrote itself, no such change is allowed.
    written = {tuple(k) for k in expected['written_helper_names']} if 'written_helper_names' in expected else None
    def hidden(module, key):
        """A helper that this module made for a definition here or in another package."""
        info = None if written is None or key in anchors or key in written else hidden_helper(key, module)
        # Most helpers are theorems. Another one must be gone everywhere, or be a
        # part of a matcher's splitter that no other module can have.
        allowed = (key in theorems or not any(key in declarations for declarations in after.values())
                   or own_private(key, module) and SPLITTER_PART.fullmatch(key[-1]))
        if info is None or not allowed:
            return None
        return dict(key=list(key), source_key=list(info[0]), command_id=None, family=info[1], hidden=True)
    wanted_modules = set(before) - whole
    if set(after) != wanted_modules:
        raise ValueError("candidate compiled inventory has unexpected modules")
    differences, unexplained, changes = {}, {}, []
    separate = separate_modules(before)
    for module in sorted(wanted_modules):
        gone = {key for e in selected if not e.whole and e.module not in separate.get(module, ()) for key in e.keys}
        wanted = {k: v for k, v in before[module].items() if k not in gone and helper(k) is None}
        actual = {k: v for k, v in after[module].items() if helper(k) is None}
        for key in wanted.keys() - actual.keys():
            item = external.get((module, key))
            if item and key not in anchors and wanted[key][1] is True:
                changes.append(dict(item, kind='disappearance', before=list(wanted.pop(key)), after=None))
        # Lean reports the first copy it loads as the owner. Removing that copy,
        # or only changing the import order, moves ownership to another copy in
        # every module that holds one. Require frozen source witnesses for the
        # surviving copies, and for the old copy unless its whole module is a
        # planned cut. If the old copy survives, its module must report the new
        # owner too. The new owner is another baseline copy or an independent
        # copy in a dependency. Both inventories list every project module, so
        # an owner outside them belongs to a dependency.
        # The identity audit must still replay each surviving module in isolation.
        for key in sorted(wanted.keys() & actual.keys(), key=repr):
            # A private helper belongs to one module, so its owner never moves.
            if wanted[key] == actual[key] or key in anchors or key[:1] == ('_private',):
                continue
            old, theorem = wanted[key]
            new = actual[key][0]
            roots = {module} | ({old, new} & before.keys())
            copies = [external.get((m, key)) for m in roots - whole]
            if (all(copies) and len({c['dependency_module'] for c in copies}) == 1
                    and old != new and theorem is True and actual[key][1] is True
                    and (old not in before or before[old].get(key) == (old, True)
                         and after.get(old, {}).get(key) in (None, (new, True)))
                    and (new not in before or key in before[new]
                         and after.get(new, {}).get(key) == (new, True))):
                changes.append(dict(external[module, key], kind='owner_change', before=list(wanted[key]),
                                    after=list(actual[key])))
                wanted[key] = actual[key]
        # A proof can make Lean store helpers for any definition, here or in another package.
        # They can go with the proof, or move to the next module that needs them.
        for kind, here, other in (('disappearance', wanted, actual), ('appearance', actual, wanted)):
            for key in sorted(here.keys() - other.keys(), key=repr):
                # If a dependency has a copy too, Lean reports the dependency as the owner.
                shared = here[key][0] not in before
                if (not shared or key in theorems) and (info := hidden(module, key)):
                    row = list(here.pop(key))
                    if shared:
                        info['shared_with'] = row[0]
                    changes.append(dict(module=module, **info, kind=kind, before=row if kind == 'disappearance' else None,
                                        after=row if kind == 'appearance' else None))
        if wanted != actual:
            differences[module] = dict(missing=sorted(repr(k) for k in wanted.keys() - actual.keys()),
                extra=sorted(repr(k) for k in actual.keys() - wanted.keys()),
                changed=sorted(repr(k) for k in wanted.keys() & actual.keys() if wanted[k] != actual[k]))
            unexplained[module] = {k for k in wanted.keys() | actual.keys() if wanted.get(k) != actual.get(k)}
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
        raise UnexplainedChanges(differences, unexplained)
    present_keys = {key for declarations in after.values() for key in declarations}
    gone = {key for e in selected if not e.whole for key in e.keys}
    def present_with(module):
        apart = separate.get(module)
        return {key for m, ds in after.items() if m not in apart for key in ds} if apart else present_keys
    retained_helpers = {}
    retained_modules = set()
    for module in wanted_modules:
        beside = present_with(module)
        for key in before[module]:
            info = helper(key)
            if info is not None and tuple(info['source_key']) in beside:
                retained_helpers[key] = dict(info)
                retained_modules.add(module)
    # Bind the exception to the actual selected source range (or whole module),
    # never merely to an arbitrary planned compiled key.
    removed_owners = []
    for witness in expected.get('removed_source_owners', []):
        if tuple(witness['key']) in present_with(witness['module']):
            continue
        parent = tuple(witness['source_key'])
        if parent not in gone and not any(parent in before.get(m, {}) for m in whole):
            continue
        if not any((e.whole and e.module in witness['aliases']) or
                   (not e.whole and e.module in witness['aliases'] and
                    e.start == witness['start'] and e.end == witness['end'] and parent in e.keys)
                   for e in selected):
            continue
        removed_owners.append(witness)
    # A splitter can appear, or disappear while its definition stays. Lean must
    # confirm that only proofs refer to it.
    owned = {tuple(w['key']) for w in removed_owners}
    hidden_helpers = [dict(key=c['key'], source_key=c['source_key'], module=c['module'], kind=c['kind'],
                           **({'shared_with': c['shared_with']} if 'shared_with' in c else {}))
                 for c in changes if c.get('hidden')]
    splitters = [dict(key=c['key'], source_key=c['source_key'], module=c['module'], kind=c['kind'])
                 for c in changes if not c.get('hidden') and c['kind'] in ('appearance', 'disappearance') and tuple(c['key']) not in owned
                 and [c['module'], False] in (c['before'], c['after'])
                 and private_splitter(c['key'], c['source_key'], c['module'])]
    # Unrelated statement-stub modules must not be co-imported into the real
    # solution environment. Include every indexed downstream root module.
    reference_modules = {w['module'] for w in [*removed_owners, *splitters, *hidden_helpers]}
    changed = True
    while changed:
        changed = False
        for row in baseline:
            if (not row.get('candidate_only') and row['module'] not in reference_modules
                    and reference_modules.intersection(row.get('imports', []))):
                reference_modules.add(row['module']); changed = True
    return dict(schema=1, rule=expected['rule'], passed=True, expected_sha256=digest(expected),
                candidate_sha256=digest(candidate), generated_changes=changes,
                removed_source_owners=removed_owners, private_splitters=splitters, hidden_helpers=hidden_helpers,
                reference_modules=sorted(reference_modules),
                actually_removed_keys=[list(k) for k in sorted(({k for ds in before.values() for k in ds} - present_keys), key=repr)],
                planned_removed_keys=[list(k) for k in sorted(gone | {k for m in whole for k in before.get(m, {})}, key=repr)],
                retained_helpers=[retained_helpers[k] for k in sorted(retained_helpers, key=repr)],
                retained_helper_modules=sorted(retained_modules),
                compiled_context_modules=[dict(module=row['module'], imports=row.get('imports', []),
                    removed=[list(k) for k in sorted(before[row['module']].keys() - after.get(row['module'], {}).keys(), key=repr)],
                    added=[list(k) for k in sorted(after.get(row['module'], {}).keys() - before[row['module']].keys(), key=repr)],
                    declarations=[dict(key=d['key'], canonical_module=d.get('canonical_module', row['module']))
                                  for d in row['declarations']]) for row in baseline],
                change_counts=dict(Counter(x["kind"] for x in changes)),
                family_counts=dict(Counter(x["family"] for x in changes)),
                records_before=sum(map(len, before.values())), records_after=sum(map(len, after.values())))


def exact_plan(baseline, selected, *, mapping=None, sources=None, paths=None, root=None, runner=None):
    """Freeze body-gate metadata before an exact-inventory path's source build.

    This adds no allowance: exact_check below first applies the original exact
    compiled inventory check, then labels any planned generated disappearances
    for the separate authoritative Lean auxiliary audit.
    """
    if mapping is None:
        from .fastmap import classify
        mapping = classify(baseline, set(), sources, paths, root,
                           runner=runner, reference_definitions=True)
    return prepare(baseline, selected, mapping)


def exact_check(baseline, candidate, selected, expected):
    from .__main__ import check_inventory
    check_inventory(baseline, candidate, selected)
    audit = check(baseline, candidate, selected, expected)
    audit['exact_compiled_inventory'] = True
    return audit
