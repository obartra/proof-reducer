"""Conservative proposals for redundant, later direct imports. No gate authority."""
import hashlib
import re
from graphlib import TopologicalSorter, CycleError

POLICY = 'earlier-exported-path-v1'


def _eligible(header, compiled):
    if header['prelude']:
        return False
    entries = header['imports']
    # Lean includes implicit regular and meta Init in compiled imports.
    if compiled != ['Init', 'Init'] + [e['name'] for e in entries]:
        return False
    return all(e['exported'] and not e['meta'] and not e['all'] for e in entries)


def propose(headers, index, sources):
    """Use only paths of surviving, ordinary exports through known root files.

    Each witness starts at an earlier direct import. Every edge along it
    survives this batch. Thus the omitted edge would revisit an already
    loaded module, without introducing any new visibility or changing order.
    Mixed visibility, unknown headers, dependencies and cycles stay intact.
    """
    compiled = {r['module']: r['imports'] for r in index}
    known = {m for m, h in headers.items()
             if m in compiled and m in sources and _eligible(h, compiled[m])}
    graph = {m: [e['name'] for e in headers[m]['imports'] if e['name'] in known
                 and headers[m]['module'] == headers[e['name']]['module']]
             for m in sorted(known)}
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError:
        return []
    retained, proposals = {}, []
    for m in order:
        retained[m] = []
        source = sources[m]
        digest = hashlib.sha256(source).hexdigest()
        reachable = {}
        previous = 0
        for e in headers[m]['imports']:
            name, start, end = e['name'], e['start'], e['end']
            if not previous <= start < end <= len(source):
                raise ValueError('invalid parsed import range')
            previous = end
            if name not in graph[m]:
                continue
            keyword = rb'public[ \t]+import' if headers[m]['module'] else rb'import'
            exact = re.fullmatch(keyword + rb'[ \t]+' + re.escape(name.encode()),
                                 source[start:end])
            left = source.rfind(b'\n', 0, start) + 1
            right = source.find(b'\n', end)
            if right < 0:
                right = len(source)
            if (name in reachable and exact and not source[left:start].strip()
                    and not source[end:right].strip()):
                proposals.append(dict(module=m, name=name, start=start, end=end,
                                      source_sha256=digest, witness=reachable[name]))
                continue
            retained[m].append(name)
            pending = [(name, [m, name])]
            while pending:
                node, path = pending.pop()
                if node in reachable:
                    continue
                reachable[node] = path
                pending.extend((child, path + [child]) for child in retained[node])
    return proposals


def plan_batch(headers, index, sources):
    """Freeze ordered compiled imports, including implicit edges, before edits."""
    cuts = propose(headers, index, sources)
    expected = {r['module']: list(r['imports']) for r in index if r['module'] in headers}
    if set(expected) != set(headers):
        raise ValueError('missing compiled import inventory')
    removed = {(c['module'], c['start']) for c in cuts}
    for m in {c['module'] for c in cuts}:
        expected[m] = ['Init', 'Init'] + [e['name'] for e in headers[m]['imports']
                                          if (m, e['start']) not in removed]
    count = sum(len(h['imports']) for h in headers.values())
    return dict(policy=POLICY, explicit_before=count, explicit_after=count-len(cuts),
                cuts=cuts, expected=expected,
                inputs={m: hashlib.sha256(sources[m]).hexdigest() for m in headers})


def verify_batch(batch, actual):
    expected = batch['expected']
    rows = [r for r in actual if r['module'] in expected]
    if len(rows) != len(expected) or {r['module']: r['imports'] for r in rows} != expected:
        raise ValueError('rebuilt ordered imports differ from frozen plan')
