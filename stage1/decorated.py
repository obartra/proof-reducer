"""Parser-certified ordinary definitions with local compiler attributes.

This widens proposals only. Retained source/compiled references and every final
inventory, build and kernel check still apply. Registration attributes stay kept.
"""
from dataclasses import asdict
import hashlib
import re
from .core import Edit
from .leanlean_tokens import remove_lean_comments
from .references import tokens

POLICY = 'parsed-compiler-attribute-definitions-v1'
# Exact bare attributes only. No arguments, scoped/local application, simp,
# csimp, extern, notation, instances, or user-defined registration attributes.
_ATTRIBUTES = re.compile(r'@\[\s*(?:expose|inline|specialize)\s*(?:,\s*(?:expose|inline|specialize)\s*)*\]\s*\Z')


def potential(mapping):
    return {c['id'] for c in mapping['commands']
            if c['bucket'] == 'syntax_attribute_scoped_initialize'
            and c.get('attribute_or_wrapper') and not c.get('attribute_reference')
            and not c.get('invalid_metadata') and not c.get('deriving')
            and not c.get('cone_keys') and c.get('records')
            and all(not mapping['records'][i]['in_cone'] and
                    not mapping['records'][i]['already_removed'] for i in c['records'])}


def certify(command, source, row):
    if hashlib.sha256(source).hexdigest() != command['source_sha256']:
        raise ValueError('decorated definition source differs from mapped source')
    if not 0 <= command['start'] < command['end'] <= len(source):
        raise ValueError('decorated definition command extent invalid')
    raw = source[command['start']:command['end']]
    ts = tokens(raw)
    if not ts or not row or row.get('id') != command['id'] or not row.get('parsed'):
        return False
    nodes = row.get('nodes', [])
    if any(not 0 <= n['start'] <= n['end'] <= len(raw) for n in nodes):
        return False
    declarations = [n for n in nodes if n['kind'] == 'Lean.Parser.Command.declaration']
    definitions = [n for n in nodes if n['kind'] == 'Lean.Parser.Command.definition'
                   and not n.get('in_value') and not n.get('in_signature')]
    if len(declarations) != 1 or len(definitions) != 1:
        return False
    declaration = declarations[0]
    if declaration['end'] != ts[-1][2] or declaration['start'] > ts[0][1]:
        return False
    if tokens(raw[:declaration['start']]):
        return False
    # Lean includes a declaration's doc comment in its AST extent, whereas the
    # reference tokenizer masks comments. Require that exact native doc node;
    # do not infer a comment/wrapper extent from source spelling.
    if declaration['start'] != ts[0][1] and not any(
            n['kind'] == 'Lean.Parser.Command.docComment' and
            n['start'] == declaration['start'] and n['end'] <= ts[0][1]
            for n in nodes):
        return False
    attrs = [n for n in nodes if n['kind'] == 'Lean.Parser.Term.attributes']
    if not attrs:
        return False
    spans = sorted((n['start'], n['end']) for n in attrs)
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        return False
    for start, end in spans:
        # Lean's actual attribute AST owns this exact range. This restrictive
        # lexical check only excludes arguments and unreviewed attribute names.
        if not _ATTRIBUTES.fullmatch(remove_lean_comments(raw[start:end].decode(), mask_strings=False)):
            return False
    # Every lexical attribute opener must belong to a certified attribute node,
    # including nested where definitions. Never guess an omitted parser range.
    openers = [ts[i][1] for i in range(len(ts)-1) if ts[i][0] == '@' and ts[i+1][0] == '[']
    return sorted(openers) == [start for start, _ in spans]


def promote(mapping, sources, syntax, shortlisted):
    promoted = []
    if 'summary' in mapping:
        mapping['summary']['classification_stage'] = ('before parser-certified compiler-attribute promotion; '
            'these upper bounds exclude later promoted proposals; final plan records the actual selected set')
    for c in mapping['commands']:
        if c['id'] not in shortlisted or not certify(c, sources[c['module']], syntax.get(c['id'])):
            continue
        c['prior_analysis_bucket'] = c['bucket']
        c['prior_analysis_reason'] = c['reason']
        c.update(bucket='deletable', reason='one Lean-parsed definition with only bare local compiler attributes',
                 compiler_attribute_policy=POLICY)
        members = [mapping['records'][i] for i in c['records']]
        for r in members:
            r.update(bucket=c['bucket'], reason=c['reason'])
        keys = tuple(sorted({tuple(r['key']) for r in members}, key=repr))
        for alias in c['aliases']:
            mapping['edits'].append(asdict(Edit(alias, c['start'], c['end'], keys)))
        promoted.append(c['id'])
    return dict(policy=POLICY, shortlisted=sorted(shortlisted), parser_certified=sorted(promoted),
                parser_retained=sorted(set(shortlisted)-set(promoted)),
                authority='proposal only; source/compiled fixed point and all final gates required')
