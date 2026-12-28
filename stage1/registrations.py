"""Let attributes and instances go when the code they are about goes.

A proof names the lemmas and instances that tactics used in it, so the reference
graph already keeps those. A few leave no trace: simp rewrites with a lemma proved
by `rfl` without recording it, and Lean unfolds coercions. One of those is removable
if it mentions a definition or type that is itself removable, because it can only
affect code that mentions the same thing.

This widens proposals only. A wrong proposal fails the build and is restored, and
every final check still applies.
"""
from dataclasses import asdict
import hashlib
import re

from .core import Edit
from .references import fixed_point, tokens
from .wrappers import nested

POLICY = 'registrations-follow-their-subject-v1'
# Attributes that only register or describe the declaration itself. Others can
# run code, change syntax or replace compiled behavior, so they always stay.
ATTRIBUTES = {
    'simp', 'simps', 'ext', 'grind', 'aesop', 'norm_cast', 'push_cast', 'norm_num', 'gcongr', 'mono', 'positivity',
    'fun_prop', 'measurability', 'continuity', 'field_simps', 'refl', 'symm', 'trans', 'congr', 'push', 'nontriviality',
    'reducible', 'semireducible', 'irreducible', 'instance_reducible', 'implicit_reducible', 'instance', 'default_instance',
    'inline', 'always_inline', 'noinline', 'expose', 'specialize', 'nospecialize', 'macro_inline',
    'elab_as_elim', 'induction_eliminator', 'cases_eliminator', 'inherit_doc', 'nolint', 'deprecated',
}
SUBJECTS = {'def', 'abbrev', 'opaque', 'structure', 'class', 'inductive'}
HEAD = re.compile(r'(?:theorem|lemma|def|abbrev|structure|class|inductive|instance)\Z')
COMMAND = 'Lean.Parser.Command.'


def adopt_derived(mapping, sources):
    """Give derived instances to the type that derives them.

    Lean names them `inst<Class><Type>` and records no source range for them.
    """
    unmapped = {}
    for i, r in enumerate(mapping['records']):
        if r['command_id'] is None:
            unmapped.setdefault((r['canonical_module'], r['name']), []).append(i)
    names = {}
    for module, name in unmapped:
        names.setdefault(module, []).append(name)
    for c in mapping['commands']:
        if not c.get('deriving') or c['kind'] not in ('structure', 'inductive', 'class') or c['aliases'] != [c['module']]:
            continue
        ts = [t for t, _, _ in tokens(sources[c['module']][c['start']:c['end']])]
        last = len(ts) - 1 - ts[::-1].index('deriving') if 'deriving' in ts else len(ts)
        classes = {t.rpartition('.')[2] for t in ts[last + 1:]}
        parent, _, short = c['anchors'][0].rpartition('.')
        prefix = parent + '.' if parent else ''
        wanted = {prefix + 'inst' + cls + short for cls in classes}
        for name in names.get(c['module'], ()):
            if any(name == w or name.startswith(w + '.') for w in wanted):
                for i in unmapped[c['module'], name]:
                    r = mapping['records'][i]
                    r['command_id'] = c['id']
                    c['records'].append(i)
                    if r['in_cone']:
                        c['cone_keys'].append(r['key'])


def potential(mapping):
    result = set()
    for c in mapping['commands']:
        if (c['bucket'] not in ('syntax_attribute_scoped_initialize', 'instance') or c.get('attribute_reference')
                or c.get('invalid_metadata') or c.get('private_selector') or c['cone_keys'] or not c['records']
                or not (c.get('attribute_or_wrapper') or c.get('deriving') or c['kind'] == 'instance')):
            continue
        members = [mapping['records'][i] for i in c['records']]
        if not any(r['in_cone'] or r['already_removed'] for r in members):
            result.add(c['id'])
    return result


def certify(c, source, row):
    """Return the declaration's kind if Lean parses exactly one plain declaration."""
    if hashlib.sha256(source).hexdigest() != c['source_sha256']:
        raise ValueError('declaration source changed after mapping')
    raw = source[c['start']:c['end']]
    ts = tokens(raw)
    if not ts or not row or row.get('id') != c['id'] or not row.get('parsed'):
        return None
    nodes = row.get('nodes', [])
    whole = [n for n in nodes if n['kind'] in (COMMAND + 'declaration', 'lemma') and not n.get('in_value')]
    if len(whole) != 1 or whole[0]['end'] != ts[-1][2]:
        return None
    first = whole[0]['start']
    if tokens(raw[:first]):
        # `omit [Fintype α] in @[simp] theorem ...` is one command too.
        chain = row.get('wrapper_chain') or []
        if len(chain) < 2 or chain[-1]['start'] != first or not nested(raw, chain):
            return None
    depth, attributes, i = 0, [], 0
    spans = sorted({(n['start'], n['end']) for n in nodes if n['kind'] == 'Lean.Parser.Term.attributes'})
    openers = [ts[k][1] for k in range(len(ts) - 1) if ts[k][0] == '@' and ts[k + 1][0] == '[']
    if sorted(openers) != [a for a, _ in spans]:
        return None
    for start, end in spans:
        # Split `@[simp, grind =]` at its outer commas.
        names, fresh = [], True
        for value, a, b in tokens(raw[start:end])[2:-1]:
            if value in '([{':
                depth += 1
            elif value in ')]}':
                depth -= 1
            elif value == ',' and depth == 0:
                fresh = True
                continue
            if fresh and value not in ('local', 'scoped', '↓', '←'):
                names.append(value)
                fresh = False
        if depth or not names or not set(names) <= ATTRIBUTES:
            return None
    inside = lambda a: any(x <= a < y for x, y in spans)
    heads = [v for v, a, _ in ts if a >= first and HEAD.match(v) and not inside(a)]
    return heads[0] if heads else None


def traceless(kind, raw):
    """Whether Lean can use this declaration in a proof without naming it there."""
    ts = [v for v, _, _ in tokens(raw)]
    if kind == 'instance':
        return any(v.rpartition('.')[2].startswith('Coe') for v in ts)
    if kind not in ('theorem', 'lemma'):
        return True
    depth = 0
    for i, v in enumerate(ts):
        depth += (v in '([{⦃') - (v in ')]}⦄') if len(v) == 1 else 0
        if v == ':=' and depth == 0:
            proof = ts[i + 1:]
            return (len(proof) < 3 and proof[:1] != ['by']) or any(p.rpartition('.')[2] in ('rfl', 'refl') for p in proof)
    return True


def promote(mapping, sources, syntax, shortlisted):
    """Make certified declarations eligible. Return those that need a removable subject."""
    conditional, promoted = set(), []
    for c in mapping['commands']:
        if c['id'] not in shortlisted:
            continue
        kind = certify(c, sources[c['module']], syntax.get(c['id']))
        if kind is None:
            continue
        # A type and its derived instances stand or fall together, and the
        # reference graph alone decides.
        if (kind not in ('structure', 'inductive', 'class')
                and traceless(kind, sources[c['module']][c['declaration_start']:c['end']])):
            conditional.add(c['id'])
        c.update(prior_analysis_bucket=c['bucket'], prior_analysis_reason=c['reason'], bucket='deletable',
                 kind=kind, reason='registered declaration; removable with the code it is about')
        members = [mapping['records'][i] for i in c['records']]
        for r in members:
            r.update(bucket=c['bucket'], reason=c['reason'])
        keys = tuple(sorted({tuple(r['key']) for r in members}, key=repr))
        for alias in c['aliases']:
            mapping['edits'].append(asdict(Edit(alias, c['start'], c['end'], keys)))
        promoted.append(c['id'])
    return conditional, dict(policy=POLICY, shortlisted=sorted(shortlisted), parser_certified=sorted(promoted),
                             need_subject=sorted(conditional))


def removable(mapping, eligible, edges, conditional, lines=frozenset()):
    """Greatest removable set in which every registration loses a subject."""
    from .leftovers import together
    attributes = {c['id'] for c in mapping['commands'] if c['id'] in lines and c['kind'] == 'attribute'}
    if not conditional and not attributes:
        return {cid for cid, value in fixed_point(eligible, edges).items() if value == 'A'}
    kinds = {c['id']: c['kind'] for c in mapping['commands']}
    subjects = {}
    for e in edges:
        if (e['consumer'] in conditional and e['producer'] not in conditional
                and kinds.get(e['producer']) in SUBJECTS):
            subjects.setdefault(e['consumer'], set()).add(e['producer'])
    eligible = set(eligible)
    while True:
        ids = {cid for cid, value in fixed_point(eligible, edges).items() if value == 'A'}
        stay = {cid for cid in conditional & ids if not subjects.get(cid, set()) & ids}
        stay |= together(ids, edges, attributes)
        if not stay:
            return ids
        eligible -= stay
