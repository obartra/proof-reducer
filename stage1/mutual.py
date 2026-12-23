"""Match complete mutual commands against the Lean parser and compiled ranges."""
from collections import defaultdict
import re

from .leanlean_tokens import remove_lean_comments
from .reference_syntax import parser_scopes
from .references import closed_removals


def requests(mapping, sources):
    """Find possible delimiters in gaps. Only Lean may authorize the range."""
    groups = defaultdict(list)
    for c in mapping['commands']:
        if b'mutual' in sources[c['module']]:
            groups[c['module']].append(c)
    blocks = {}
    queries = []
    next_id = max((c['id'] for c in mapping['commands']), default=-1) + 1
    for module, commands in groups.items():
        data = sources[module]
        pending = []
        previous = 0
        for c in [*sorted(commands, key=lambda x: x['start']), None]:
            gap = data[previous:c['start'] if c else len(data)].decode()
            masked = remove_lean_comments(gap, mask_strings=True)
            for match in re.finditer(r'(?<![\w.\x27«])(mutual|end)(?![\w.\x27»])', masked):
                if match[1] == 'mutual':
                    start = previous + len(gap[:match.start()].encode())
                    prefix = remove_lean_comments(data[:start].decode(), mask_strings=True)
                    wrapped = bool(re.search(r'\bin\s*$', prefix))
                    pending.append((start, [], wrapped or bool(pending)))
                elif pending:
                    start, members, unsafe = pending.pop()
                    if not members:
                        continue
                    end = previous + len(gap[:match.end()].encode())
                    blocks[next_id] = (start, end, members, unsafe)
                    queries.append(dict(id=next_id, text=data[start:end].decode(),
                                        parser_scopes=parser_scopes(data, start)))
                    next_id += 1
            if c:
                for _, members, _ in pending:
                    members.append(c)
                previous = c['end']
        for start, members, _ in pending:
            blocks[next_id] = (start, len(data), members, True)
            next_id += 1
    return blocks, queries


def protect(blocks, syntax, eligible, edges):
    """Keep ambiguous blocks and restore any dependencies they need."""
    keep = set()
    safe = []
    for key, (start, end, members, unsafe) in blocks.items():
        row = syntax.get(key, {})
        nodes = row.get('nodes', [])
        ids = {c['id'] for c in members}
        ranges = [[c['start']-start, c['end']-start] for c in members]
        if (unsafe or not ids or not ids <= eligible or
                any(c['aliases'] != [c['module']] for c in members) or
                not row.get('parsed') or not nodes or
                nodes[0]['kind'] != 'Lean.Parser.Command.mutual' or
                nodes[0]['start'] != 0 or nodes[0]['end'] != end-start or
                row.get('mutual_members') != ranges):
            keep.update(ids)
        else:
            safe.append((start, end, members))
    return closed_removals(eligible-keep, eligible, edges), safe


def bind(mapping, blocks, selected, edges):
    """Make profile filtering and failed-build recovery restore entire groups."""
    groups = []
    for start, end, members in blocks:
        ids = [c['id'] for c in members]
        groups.extend(dict(consumer=a, producer=b, kind='mutual')
                      for a, b in zip(ids, ids[1:]+ids[:1]) if a != b)
    # A block with an already retained member cannot lose its remaining members.
    all_ids = {c['id'] for _, _, members in blocks for c in members}
    selected = closed_removals(selected, selected | all_ids, [*edges, *groups])
    edits = {(e['module'], e['start'], e['end']): e for e in mapping['edits']}
    for start, end, members in blocks:
        if not all(c['id'] in selected for c in members):
            continue
        for c in (members if len(members) == 1 else [members[0], members[-1]]):
            edit = edits[c['module'], c['start'], c['end']]
            c['member_range'] = [c['start'], c['end']]
            if c is members[0]:
                c['start'] = edit['start'] = start
            if c is members[-1]:
                c['end'] = edit['end'] = end
    return selected, groups
