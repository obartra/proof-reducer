"""Propose whole contextual commands before the joint reference fixed point."""
from dataclasses import asdict
import hashlib

from .categories import source_category
from .core import Edit
from .references import tokens

POLICY = 'nested-command-ranges-v1'
COMMAND = 'Lean.Parser.Command.'
HEADS = {'open', 'omit', 'include', 'variable', 'set_option'}


def potential(mapping, sources):
    result = set()
    for c in mapping['commands']:
        if (c['bucket'] != 'syntax_attribute_scoped_initialize' or
                c.get('attribute_reference') or c.get('attribute_or_wrapper') or
                c.get('invalid_metadata') or c.get('deriving') or c['cone_keys'] or
                len(c.get('anchors', [])) != 1 or c['aliases'] != [c['module']]):
            continue
        members = [mapping['records'][i] for i in c['records']]
        if any(r['already_removed'] or r['in_cone'] or r['command_id'] != c['id']
               or r['canonical_module'] != c['module'] for r in members):
            continue
        if sum(r['name'] == c['anchors'][0] and r['module'] == c['module']
               for r in members) != 1:
            continue
        raw = sources[c['module']][c['start']:c['end']]
        if c.get('private_selector') or raw.lstrip().split(None, 1)[:1] in ([h.encode()] for h in HEADS):
            result.add(c['id'])
    return result


def nested(raw, chain):
    """Whether Lean parsed `raw` as `<head> in ... <command>` with only known heads."""
    stop = len(raw)
    if raw[:chain[0]['start']].strip() or any(n['end'] != stop for n in chain):
        return False
    return all(head['kind'] in {COMMAND + h for h in HEADS} and
               0 <= head['start'] < head['head_end'] <= head['in_start'] < head['in_end'] <= child['start'] < stop and
               raw[head['in_start']:head['in_end']] == b'in'
               for head, child in zip(chain, chain[1:]))


def certify(c, source, row):
    if hashlib.sha256(source).hexdigest() != c['source_sha256']:
        raise ValueError('wrapper source changed after mapping')
    if not row or row.get('id') != c['id'] or not row.get('parsed'):
        return None
    chain = row.get('wrapper_chain') or []
    if c.get('private_selector') and not chain:
        chain = row.get('nodes', [])[:1]
        if not chain or chain[0]['start'] != 0:
            return None
    elif len(chain) < 2:
        return None
    raw = source[c['start']:c['end']]
    stop = len(raw)
    if not nested(raw, chain):
        return None
    leaf = chain[-1]
    start = leaf['start']
    if c['declaration_start'] != c['start'] + start:
        return None
    ts = tokens(raw[start:])
    if len(ts) < 2:
        return None
    private = ts[0][0] == 'private'
    if private:
        if (len(ts) < 3 or ts[1][0] not in ('theorem', 'lemma') or
                not c['anchors'][0].startswith('_private.' + c['module'] + '.') or
                not any(n['kind'] == COMMAND + 'private' and n['start'] == start
                        for n in row['nodes'])):
            return None
        ts = ts[1:]
    elif c.get('private_selector'):
        return None
    kind, name = ts[0][0], ts[1][0]
    expected = {'theorem': 'theorem', 'def': 'definition', 'lemma': 'lemma'}
    if kind not in expected or leaf['kind'] != ('lemma' if kind == 'lemma' else COMMAND + 'declaration'):
        return None
    anchor = c['anchors'][0]
    if (c['selection_start'] != c['declaration_start'] + ts[1][1] or
            not (anchor == name or anchor.endswith('.' + name))):
        return None
    nodes = row.get('nodes', [])
    if any(n['kind'] == 'Lean.Parser.Term.attributes' for n in nodes):
        return None
    if kind != 'lemma' and not any(n['kind'] == COMMAND + expected[kind]
                                  and n['start'] == start + ts[0][1] and n['end'] == stop
                                  for n in nodes):
        return None
    return kind


def promote(mapping, sources, syntax, shortlisted):
    promoted = []
    for c in mapping['commands']:
        if c['id'] not in shortlisted:
            continue
        source = sources[c['module']]
        kind = certify(c, source, syntax.get(c['id']))
        if not kind:
            continue
        category, reason = source_category(source[c['declaration_start']:c['end']])
        c.update(prior_analysis_bucket=c['bucket'], prior_analysis_reason=c['reason'],
                 bucket='deletable', reason='parser-certified contextual declaration',
                 kind=kind, category=category, category_reason=reason,
                 wrapper_chain=syntax[c['id']].get('wrapper_chain', []))
        members = [mapping['records'][i] for i in c['records']]
        for r in members:
            r.update(bucket=c['bucket'], reason=c['reason'])
        keys = tuple(sorted({tuple(r['key']) for r in members}, key=repr))
        mapping['edits'].append(asdict(Edit(c['module'], c['start'], c['end'], keys)))
        promoted.append(c['id'])
    return dict(policy=POLICY, shortlisted=sorted(shortlisted), parser_certified=promoted)
