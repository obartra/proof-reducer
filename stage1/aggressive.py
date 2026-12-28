"""Opt-in public API proposals only; these labels never authorize a source edit."""
import hashlib
import re
from .leanlean_tokens import remove_lean_comments
from .references import fixed_point, tokens

POLICY = 'aggressive-public-api-proposals-v1'
# Narrow lexical shortlist only. Lean's unchanged parser must certify one whole
# declaration before a proposal is reported. Wrappers and attribute arguments
# stay unknown; external `attribute` registrations stay protected.
_HEAD = re.compile(r'^\s*(?P<attrs>(?:@\[\s*[\w.]+(?:\s*,\s*[\w.]+)*\s*\]\s*)*)'
                   r'(?:(?:public|protected|noncomputable)\s+)*'
                   r'(?P<kind>theorem|lemma|instance)\b')


def potential(mapping, sources):
    """Authenticate mapped ranges and shortlist root declarations outside cone."""
    result = {}
    for c in mapping['commands']:
        raw = sources[c['module']]
        if hashlib.sha256(raw).hexdigest() != c['source_sha256']:
            raise ValueError('aggressive proposal source differs from authenticated mapping')
        start, end = c['start'], c['end']
        if not 0 <= start < end <= len(raw):
            raise ValueError('aggressive proposal command extent invalid')
        if (c['bucket'] not in {'instance', 'syntax_attribute_scoped_initialize'} or
                c.get('cone_keys') or c.get('invalid_metadata') or c.get('deriving') or
                c.get('attribute_reference') or not c.get('records')):
            continue
        members = [mapping['records'][i] for i in c['records']]
        if any(r['command_id'] != c['id'] or r['in_cone'] or r['already_removed']
               for r in members):
            continue
        text = remove_lean_comments(raw[start:end].decode(), mask_strings=True)
        head = _HEAD.match(text)
        if head and (head['kind'] == 'instance' or head['attrs']):
            result[c['id']] = 'instance' if head['kind'] == 'instance' else 'attribute_lemma'
    return result


def parsed_declaration(command, source, row, kind):
    """Exact parser coverage, no source extent inferred from a spelling pattern."""
    if not row or not row.get('parsed') or row.get('id') != command['id']:
        return False
    raw = source[command['start']:command['end']]
    ts = tokens(raw)
    if not ts:
        return False
    start, end = ts[0][1], ts[-1][2]
    nodes = row.get('nodes', [])
    if any(not 0 <= n['start'] <= n['end'] <= len(raw) for n in nodes):
        return False
    declarations = [n for n in nodes if n['kind'] == 'Lean.Parser.Command.declaration']
    required = 'Lean.Parser.Command.instance' if kind == 'instance' else 'Lean.Parser.Command.theorem'
    return (len(declarations) == 1 and declarations[0]['start'] == start and
            declarations[0]['end'] == end and
            sum(n['kind'] == required and not n.get('in_value') and
                not n.get('in_signature') for n in nodes) == 1)


def propose(mapping, sources, syntax, kinds, edges, ordinary_ids):
    """Keep every candidate with a surviving source or compiled-term consumer.

    This is a joint hypothetical deletion set, not accepted removals. Unknown
    consumers (including None) anchor their producers. The original source and
    ordinary deletion plan are never modified by this report-only mode.
    """
    commands = {c['id']: c for c in mapping['commands']}
    parsed = {cid for cid, kind in kinds.items()
              if parsed_declaration(commands[cid], sources[commands[cid]['module']],
                                    syntax.get(cid), kind)}
    classes = fixed_point(set(ordinary_ids) | parsed, edges)
    # The ordinary plan already removes some of these.
    proposed = {cid for cid in parsed - set(ordinary_ids) if classes[cid] == 'A'}
    return dict(policy=POLICY, category='public_api_removal',
                shortlisted_commands=len(kinds),
                command_ids=sorted(proposed), kinds={str(cid): kinds[cid] for cid in sorted(proposed)},
                parser_retained=sorted(set(kinds) - parsed),
                kept_reference_retained=sorted(parsed - proposed - set(ordinary_ids)),
                ordinary_command_ids=sorted(ordinary_ids),
                scope='joint hypothetical ordinary plus public-API deletion set; mapped root source commands only',
                gate_tier=None, trim_supported=False, cluster_bisection_run=False,
                limitation='Analysis proposals only. Elaboration and attribute effects may be absent from references; current full gate and cluster bisection are required before edits.')
