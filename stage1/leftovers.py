"""Let `variable` and `attribute` lines go with the code they mention.

A line such as `variable {Q : Network S R}` keeps `Network` alive even when no
remaining declaration uses `Q`. Each such line becomes its own removable command:

- A `variable` line stays while a kept declaration in its scope mentions one of
  its names. Instance binders count for the variables that they mention.
- An `attribute [...] name` line stays while any of its names stays.
- A `universe` line stays while anything in its scope uses one of its names.
- `open`, `set_option`, `include` and `omit` lines, and matching
  `namespace ... end` and `section ... end` lines, stay while anything stays
  between them. A namespace also stays while kept code opens it.
- `#print` and `#check` lines only show a message, so they always go. Nothing
  stays because one of them mentions it.

This widens proposals only. The build and the final checks still decide.
"""
from bisect import bisect_right
from dataclasses import asdict
import re

from .core import Edit
from .references import IDENT, masked, tokens

POLICY = 'leftover-lines-v3'
MESSAGE = {'#print', '#check'}
CONTEXT = {'open', 'set_option', 'include', 'omit'}
START = re.compile(rb'(?m)^(variable|attribute|open|universe|set_option|include|omit|#print|#check)\b')
NEXT = re.compile(rb'(?m)^[^\s]')
SCOPE = re.compile(rb'(?m)^[ \t]*((?:@\[[^\]\n]*\][ \t]*)?((?:public[ \t]+|noncomputable[ \t]+|meta[ \t]+)*section|namespace|end|mutual)\b[^\n]*)')
SCOPE_LINE = re.compile(rb'(?:@\[[^\]\n]*\][ \t]*)?(?:\w+[ \t]+)*?(section|namespace|end)(?:[ \t]+([^\s:=()]+))?[ \t\r]*')
OPENING = re.compile(r'\b(?:open|export)\b[^\n]*'.encode())
OPEN, CLOSE = {'(': ')', '[': ']', '{': '}', '⦃': '⦄'}, {')', ']', '}', '⦄'}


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
    """Return where the section or namespace around each offset ends, and matching line pairs."""
    stack, ends, pairs = [], [], []
    for match in SCOPE.finditer(clean):
        line = SCOPE_LINE.fullmatch(match[1])
        name = line[2] if line else None
        here = (match.start(1), match.start(1) + len(match[1].rstrip()))
        if match[2] != b'end':
            stack.append((match.start(), here, name, line))
        elif stack:
            start, opener, wanted, known = stack.pop()
            ends.append((start, match.start()))
            if line and known and name == wanted:
                pairs.append((opener, here, name.decode() if name and known[1] == b'namespace' else None))
    ends += [(entry[0], len(clean)) for entry in stack]
    return lambda offset: min((b for a, b in ends if a < offset < b), default=len(clean)), pairs


def add(mapping, sources):
    """Add each line as a command. Return the edges that keep it."""
    commands, edges, added, opens, namespaces = mapping['commands'], [], [], [], []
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
            row = dict(start=match.start(), end=end, kind=match[1].decode(), text=raw[len(match[1]):].decode())
            if re.search(rb'\bin$', raw):
                continue
            # Another command can need this one, such as `#guard_msgs in`.
            if row['kind'] in MESSAGE and re.search(rb'\bin$', clean[:match.start()].rstrip()):
                continue
            if row['kind'] == 'variable':
                row['names'] = binders(raw)
                if row['names'] is None:
                    continue
            lines.append(row)
        until, pairs = scopes(clean)
        for opener, closer, name in pairs:
            if not inside(opener[0]) and not inside(closer[0]):
                first = dict(start=opener[0], end=opener[1], kind='scope', name=name, close=closer[0])
                lines += [first, dict(start=closer[0], end=closer[1], kind='scope', opener=first)]
        if not lines:
            continue
        known = set().union(*(r['names'][0] for r in lines if r['kind'] == 'variable'))
        words = [(v.split('.')[0], a) for v, a, _ in tokens(clean)]
        for row in lines:
            row['id'] = following
            following += 1
        spans = sorted((r['start'], r['end'], r['id']) for r in lines)
        firsts = [a for a, _, _ in spans]
        def holder(offset, starts=starts, cs=cs, firsts=firsts, spans=spans):
            j = bisect_right(starts, offset) - 1
            if j >= 0 and offset < cs[j]['end']:
                return cs[j]['id']
            j = bisect_right(firsts, offset) - 1
            return spans[j][2] if j >= 0 and offset < spans[j][1] else None
        for match in OPENING.finditer(clean):
            parts = {p for value, _, _ in tokens(match[0])[1:] for p in value.split('.')}
            opens.append((parts, holder(match.start())))
        holders = [holder(a) for _, a in words]
        offsets = [a for _, a in words]
        between = lambda a, b: set(holders[bisect_right(offsets, a - 1):bisect_right(offsets, b - 1)])
        for row in lines:
            commands.append(dict(id=row['id'], module=module, path=cs[0]['path'], start=row['start'], end=row['end'],
                declaration_start=row['start'], selection_start=row['start'], anchors=[], records=[], cone_keys=[],
                aliases=[module], kind=row['kind'], attribute_or_wrapper=False, deriving=False, leftover=True,
                source_sha256=cs[0]['source_sha256'], bucket='deletable', reason='line that only mentions removed code'))
            mapping['edits'].append(asdict(Edit(module, row['start'], row['end'], ())))
            added.append(row['id'])
            if row['kind'] == 'attribute' or row['kind'] in MESSAGE:
                continue
            if row['kind'] == 'variable':
                bound, instance, bare = row['names']
                names = bound | instance & known
                everyone = bare or not names
                limit = until(row['start'])
                users = {holder(a) for word, a in words if row['end'] <= a < limit and (everyone or word in names)}
            elif row['kind'] == 'universe':
                names, limit = set(row['text'].split()), until(row['start'])
                users = {holder(a) for word, a in words if row['end'] <= a < limit and word in names}
            elif row['kind'] in CONTEXT:
                users = between(row['end'], until(row['start']))
            elif 'opener' in row:
                users = {row['opener']['id']}
            else:
                users = between(row['end'], row['close']) | {holder(row['close'])}
                if row['name']:
                    namespaces.append((row['name'].split('.'), row['id']))
            users.discard(row['id'])
            for consumer in users:
                edges.append(dict(producer=row['id'], consumer=consumer, module=module, kind=row['kind'], strippable=False))
    for parts, row in namespaces:
        for opened, consumer in opens:
            if opened.intersection(parts):
                edges.append(dict(producer=row, consumer=consumer, module=None, kind='open', strippable=False))
    # Text such as a notation or `#eval` belongs to no command. Keep what it needs.
    kept = {e['producer'] for e in edges if e['consumer'] is None}
    while more := {e['producer'] for e in edges if e['consumer'] in kept} - kept:
        kept |= more
    for c in commands:
        if c['id'] in kept:
            c.update(bucket='kept', reason='needed outside declarations')
    added = [i for i in added if i not in kept]
    edges = [e for e in edges if e['consumer'] is not None]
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
        if e['consumer'] in lines and e['kind'] not in CONTEXT | {'scope', 'variable'}:
            subjects.setdefault(e['consumer'], set()).add(e['producer'])
    return {line for line in lines & ids if not subjects.get(line) or not subjects[line] <= ids}
