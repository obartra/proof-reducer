"""Let `variable` and `attribute` lines go with the code they mention.

A line such as `variable {Q : Network S R}` keeps `Network` alive even when no
remaining declaration uses `Q`. Each such line becomes its own removable command:

- A `variable` line stays while a kept declaration in its scope mentions one of
  its names. Instance binders count for the variables that they mention.
- An `attribute [...] name` line stays while any of its names stays.

This widens proposals only. The build and the final checks still decide.
"""
from bisect import bisect_right
from dataclasses import asdict
import re

from .core import Edit
from .leanlean_tokens import remove_lean_comments
from .references import IDENT, tokens

POLICY = 'leftover-variable-and-attribute-lines-v1'
START = re.compile(rb'(?m)^(variable|attribute)\b')
NEXT = re.compile(rb'(?m)^[^\s]')
SCOPE = re.compile(rb'(?m)^[ \t]*(?:@\[[^\]\n]*\][ \t]*)?((?:public[ \t]+|noncomputable[ \t]+|meta[ \t]+)*section|namespace|end|mutual)\b')
OPEN, CLOSE = {'(': ')', '[': ']', '{': '}', '⦃': '⦄'}, {')', ']', '}', '⦄'}


def masked(data):
    """Blank out comments and strings without moving any byte."""
    text = data.decode()
    clean = remove_lean_comments(text, mask_strings=True)
    return b''.join(new.encode() if new == old else b'\n' if old == '\n' else b' ' * len(old.encode())
                    for old, new in zip(text, clean, strict=True))


def binders(raw):
    """Names that a `variable` command binds, and names inside its instance binders."""
    bound, instance, depth, group, bare = set(), set(), 0, [], False
    for value, _, _ in tokens(raw)[1:]:
        if value in OPEN:
            depth += 1
            if depth == 1:
                kind, group = value, []
                continue
        if value in CLOSE:
            depth -= 1
            if depth < 0:
                return None
            if depth == 0:
                named = group[:group.index(':')] if ':' in group else group if kind != '[' else []
                if kind == '[' and (':' not in group or len(named) != 1):
                    names = {v.split('.')[0] for v in group if re.fullmatch(IDENT + r'(?:\.' + IDENT + r')*', v)}
                    instance |= names
                    bare |= not names
                else:
                    bound |= set(named)
                    if kind == '[':
                        instance |= {v.split('.')[0] for v in group[2:]}
                continue
        if depth == 0:
            return None
        group.append(value)
    return None if depth else (bound, instance, bare)


def scopes(clean):
    """Return where the section or namespace around each offset ends."""
    stack, ends = [], []
    for match in SCOPE.finditer(clean):
        if match[1] == b'end':
            if stack:
                ends.append((stack.pop(), match.start()))
        else:
            stack.append(match.start())
    ends += [(start, len(clean)) for start in stack]
    return lambda offset: min((b for a, b in ends if a < offset < b), default=len(clean))


def add(mapping, sources):
    """Add each line as a command. Return the edges that keep it."""
    commands, edges, added = mapping['commands'], [], []
    ranges = {}
    for c in commands:
        for module in c['aliases']:
            ranges.setdefault(module, []).append(c)
    paths = {}
    for c in commands:
        paths.setdefault(c['path'], set()).update(c['aliases'])
    following = max((c['id'] for c in commands), default=-1) + 1
    for module, data in sources.items():
        cs = sorted(ranges.get(module, []), key=lambda c: c['start'])
        # A file compiled as two modules needs one decision for both.
        if not cs or paths[cs[0]['path']] != {module}:
            continue
        starts = [c['start'] for c in cs]
        inside = lambda offset: (j := bisect_right(starts, offset) - 1) >= 0 and offset < cs[j]['end']
        clean, lines = masked(data), []
        for match in START.finditer(clean):
            if inside(match.start()):
                continue
            stop = NEXT.search(clean, match.end())
            stop = min([stop.start() if stop else len(clean), *[s for s in starts if s > match.start()][:1]])
            end = match.start() + len(clean[match.start():stop].rstrip())
            raw = clean[match.start():end]
            row = dict(start=match.start(), end=end, kind=match[1].decode())
            if re.search(rb'\bin$', raw):
                continue
            if row['kind'] == 'variable':
                row['names'] = binders(raw)
                if row['names'] is None:
                    continue
            lines.append(row)
        if not lines:
            continue
        known = set().union(*(r['names'][0] for r in lines if r['kind'] == 'variable'))
        until = scopes(clean)
        words = [(v.split('.')[0], a) for v, a, _ in tokens(clean)]
        for row in lines:
            row['id'] = following
            following += 1
        spans = sorted((r['start'], r['end'], r['id']) for r in lines)
        def holder(offset):
            j = bisect_right(starts, offset) - 1
            if j >= 0 and offset < cs[j]['end']:
                return cs[j]['id']
            return next((i for a, b, i in spans if a <= offset < b), None)
        for row in lines:
            commands.append(dict(id=row['id'], module=module, path=cs[0]['path'], start=row['start'], end=row['end'],
                declaration_start=row['start'], selection_start=row['start'], anchors=[], records=[], cone_keys=[],
                aliases=[module], kind=row['kind'], attribute_or_wrapper=False, deriving=False, leftover=True,
                source_sha256=cs[0]['source_sha256'], bucket='deletable', reason='line that only mentions removed code'))
            mapping['edits'].append(asdict(Edit(module, row['start'], row['end'], ())))
            added.append(row['id'])
            if row['kind'] == 'variable':
                bound, instance, bare = row['names']
                names = bound | instance & known
                everyone = bare or not names
                limit = until(row['start'])
                users = {holder(a) for word, a in words if row['end'] <= a < limit and (everyone or word in names)}
                if None in users:
                    # Text such as `include h` or a notation needs it. Keep it.
                    mapping['commands'][-1].update(bucket='kept', reason='named outside declarations')
                    added.pop()
                    continue
                for consumer in sorted(users):
                    edges.append(dict(producer=row['id'], consumer=consumer, module=module, kind='variable', strippable=False))
    release(mapping, added)
    return edges, set(added)


def release(mapping, added):
    """Make a declaration eligible again if only these lines mentioned it outside declarations."""
    from .fastmap import PLAIN
    lines = {}
    for c in mapping['commands']:
        if c.get('leftover'):
            lines.setdefault(c['module'], []).append((c['start'], c['end']))
    for c in mapping['commands']:
        uses = c.get('outside_uses')
        if (not uses or c['cone_keys'] or c.get('invalid_metadata') or not c['records'] or
                not all(any(a <= offset < b for a, b in lines.get(module, ())) for module, offset in uses)):
            continue
        c.pop('attribute_reference')
        members = [mapping['records'][i] for i in c['records']]
        if (c.get('private_selector') or c['attribute_or_wrapper'] or c['deriving'] or c['kind'] not in PLAIN
                or any(r['already_removed'] for r in members)):
            continue
        c.update(bucket='deletable', reason='mentioned outside declarations only by a removable line')
        for r in members:
            r.update(bucket=c['bucket'], reason=c['reason'])
        keys = tuple(sorted({tuple(r['key']) for r in members}, key=repr))
        for alias in c['aliases']:
            mapping['edits'].append(asdict(Edit(alias, c['start'], c['end'], keys)))


def together(ids, edges, lines):
    """An attribute line leaves only if everything it names leaves."""
    subjects = {}
    for e in edges:
        if e['consumer'] in lines:
            subjects.setdefault(e['consumer'], set()).add(e['producer'])
    return {line for line in lines & ids if not subjects.get(line) or not subjects[line] <= ids}
