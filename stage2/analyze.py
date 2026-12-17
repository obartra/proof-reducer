# Release export: machine-specific locations replaced with home/environment expressions.
"""Measurement ledgers; no source edits or project elaboration."""
import os
import collections, functools, gzip, hashlib, json, pathlib, random, re, sqlite3, sys
sys.setrecursionlimit(30000)
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
from stage1.references import tokens
from stage1.leanlean_tokens import count_lean_tokens_in_source, remove_lean_comments
G = pathlib.Path(os.environ.get('STAGE2_RUN_ROOT', str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205'))

def dump(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False) + '\n')

def bodypart(text):
    stack = []
    local_assignments = []
    for value, a, b in tokens(text.encode()):
        if value in ('let', 'letI', 'have'):
            local_assignments.append(len(stack))
        if value == ':=':
            if len(stack) in local_assignments:
                local_assignments.remove(len(stack))
            elif not stack:
                return (text.encode()[b:].decode(), b)
        if value in ('(', '[', '{', '⦃'):
            stack.append(value)
        elif value in (')', ']', '}', '⦄') and stack:
            stack.pop()
    return ('', None)

def load(project):
    data = json.loads((G / project / 'input.json').read_text())
    ds = data['commands']
    by_pair = {}
    byname = collections.defaultdict(set)
    for d in ds:
        for m in d['modules']:
            by_pair[m, d['name']] = d['id']
        byname[d['name']].add(d['id'])
        body, offset = bodypart(d['source'])
        d['body'] = body
        d['body_offset'] = offset
        b = remove_lean_comments(body).strip()
        b = re.sub('^by\\s*', '', b)
        d['proof_tokens'] = count_lean_tokens_in_source(b) if offset is not None else d['proof_tokens']

    def owner(module, name):
        if not name:
            return None
        while name:
            if (module, name) in by_pair:
                return by_pair[module, name]
            if len(byname.get(name, ())) == 1:
                return next(iter(byname[name]))
            name = name.rsplit('.', 1)[0] if '.' in name else ''
        return None
    records = []
    info = {}
    actualowners = collections.defaultdict(set)
    moduleimports = {}
    for f in [*sorted((G / project / 'compiled').glob('*.jsonl')), *sorted((G / project / 'additional').glob('*.jsonl')), *sorted((G / project / 'aliases').glob('*.jsonl'))]:
        for line in f.open():
            row = json.loads(line)
            if 'complete' in row:
                moduleimports[row['complete']] = row['imports']
                continue
            if 'normalized' in row:
                row['statement_hash'] = hashlib.sha256(json.dumps(row.pop('normalized'), sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
            records.append(row)
            actualowners[row['name']].add(row['module'])
            if 'statement_hash' in row or 'normalization_error' in row:
                cid = by_pair.get((row['module'], row['name']))
                if cid is not None:
                    if cid in info and info[cid].get('statement_hash') != row.get('statement_hash'):
                        raise ValueError('conflicting source type copies')
                    info[cid] = row
    records = list({(r['module'], r['name']): r for r in records}.values())
    for d in ds:
        if d['id'] in info:
            d['compiled_kind'] = info[d['id']]['kind']
            d['theorem'] = info[d['id']]['theorem']
            if 'statement_hash' in info[d['id']]:
                d['statement_hash'] = info[d['id']]['statement_hash']
    modulepaths = {m['module']: m['source'] for m in data['modules']}
    sourceuses = collections.defaultdict(dict)
    refmods = collections.defaultdict(set)
    allrefs = collections.defaultdict(list)
    for ref in data['references']:
        target = owner(ref['target_module'], ref['target'])
        user = owner(ref['module'], ref['owner'])
        if user is not None:
            allrefs[user].append(ref)
        if target is None or user == target:
            continue
        module = ref['module']
        modulepath = modulepaths[module]
        key = (modulepath, ref['start'], ref['end'])
        sourceuses[target][key] = dict(ref, user_id=user, position='body' if user is not None and ds[user]['body_offset'] is not None and (ref['start'] >= ds[user]['start'] + ds[user]['body_offset']) else 'statement_or_other')
        refmods[target].add(module)
    compiledusers = collections.defaultdict(set)
    compiledmods = collections.defaultdict(set)
    cmddeps = collections.defaultdict(set)
    for row in records:
        user = owner(row['module'], row['name'])
        for dep in set(row['body_deps'] + row['type_deps']):
            target = owner('', dep)
            if target is None or user == target:
                continue
            compiledusers[target].add(user if user is not None else 'unmapped:' + row['module'] + ':' + row['name'])
            compiledmods[target].add(row['module'])
            if user is not None:
                cmddeps[user].add(target)
    for d in ds:
        i = d['id']
        d['source_use_count'] = len(sourceuses[i])
        d['source_user_count'] = len({u['user_id'] for u in sourceuses[i].values()})
        d['compiled_user_count'] = len(compiledusers[i])
        d['compiled_unmapped_users'] = sum((isinstance(x, str) for x in compiledusers[i]))
    db = pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/overnight-1201/workblock-1201') / ('grh-frontier-profile/index-0-256.sqlite' if project == 'grh' else 'nonvanishing-declarations/evidence/000002-stream-cone.sqlite')
    sql = sqlite3.connect('file:' + str(db) + '?mode=ro&immutable=1', uri=True)
    graph = {m: json.loads(imps) for m, imps in sql.execute('select name,imports from modules where indexed=1')}
    for m, imports in moduleimports.items():
        assert graph[m] == imports, ('import drift', m)
    names = sorted(set(graph) | {x for v in graph.values() for x in v})
    idx = {m: i for i, m in enumerate(names)}

    @functools.lru_cache(None)
    def ancestors(m):
        b = 1 << idx[m]
        for child in graph.get(m, []):
            b |= ancestors(child)
        return b
    for m in names:
        ancestors(m)
    roots = set(moduleimports)
    fanout = {m: sum((bool(ancestors(u) & 1 << idx[m]) for u in roots)) for m in roots}
    needs = {n for r in records for n in r['body_deps'] + r['type_deps']}
    owners = collections.defaultdict(set)
    for encoded, mod in sql.execute('select id,owner from declarations'):
        name = '.'.join(map(str, json.loads(encoded)))
        if name in needs and mod not in roots:
            owners[name].add(mod)
    sql.close()
    for n, ms in actualowners.items():
        owners[n].update(ms)
    ownerbits = {n: sum((1 << idx[m] for m in ms if m in idx)) for n, ms in owners.items()}

    def descendant_hits(start, group):
        seen = set()
        pending = list(cmddeps[start])
        while pending:
            c = pending.pop()
            if c in seen:
                continue
            if c in group and c != start:
                return True
            seen.add(c)
            pending.extend(cmddeps[c] - seen)
        return False
    normalized = collections.defaultdict(list)
    for d in ds:
        if d.get('theorem') and d['kind'] in ('lemma', 'theorem') and (not d['compound']) and d.get('statement_hash') and (d['proof_tokens'] is not None):
            normalized[d['statement_hash']].append(d)
    clusters = []
    duplicate_savings = {}
    for hash_, members in sorted(normalized.items()):
        if len(members) < 2:
            continue
        group = {d['id'] for d in members}
        ordered = sorted(members, key=lambda d: (d['proof_tokens'], d['name'], d['module']))
        shortest = ordered[0]
        independent = [d for d in ordered if not descendant_hits(d['id'], group)]
        keeper = independent[0] if independent else None
        users = set().union(*(compiledmods[d['id']] | refmods[d['id']] for d in members))
        membersmods = {m for d in members for m in d['modules']}
        usermods = users | membersmods
        common = None
        for m in usermods:
            common = ancestors(m) if common is None else common & ancestors(m)
        candidates = [m for m in roots if common is not None and common & 1 << idx[m]]
        ready = []
        unknown = []
        if keeper:
            deps = set(info[keeper['id']]['type_deps'] + info[keeper['id']]['body_deps'])
            depbits = []
            for dep in deps:
                if owner('', dep) == keeper['id']:
                    continue
                if not ownerbits.get(dep):
                    unknown.append(dep)
                else:
                    depbits.append(ownerbits[dep])
            if not unknown:
                ready = [m for m in candidates if all((ancestors(m) & b for b in depbits))]
        host = keeper['module'] if keeper and keeper['module'] in ready else min(ready, key=lambda m: (fanout[m], m)) if ready else None
        saving = sum((d['proof_tokens'] for d in members)) - shortest['proof_tokens']
        viable = sum((max(0, d['proof_tokens'] - 1) for d in members if keeper and d['id'] != keeper['id'])) if host else 0
        cluster = dict(id=len(clusters), statement_hash=hash_, members=[{k: d[k] for k in ('id', 'name', 'module', 'modules', 'path', 'line', 'proof_tokens', 'command_tokens', 'decorated')} for d in ordered], shortest=shortest['id'], independent_keeper=keeper['id'] if keeper else None, shortest_depends_on_cluster=descendant_hits(shortest['id'], group), common_ancestor_candidates=sorted(candidates), existing_import_host=host, unknown_keeper_dependencies=unknown, user_modules=sorted(users), proof_token_upper_bound=saving, existing_import_alias_estimate=viable)
        clusters.append(cluster)
        if keeper and host:
            for d in members:
                if d['id'] != keeper['id']:
                    duplicate_savings[d['id']] = max(0, d['proof_tokens'] - 1)
    wrappers = []
    external = collections.defaultdict(set)
    type_byname = {d['name']: d.get('statement_hash') for d in ds}
    for d in ds:
        if d['id'] not in info or (d['compound'] and d['kind'] != 'alias') or (not d.get('statement_hash')) or (d['kind'] not in ('lemma', 'theorem', 'def', 'abbrev', 'opaque', 'alias')):
            continue
        row = info[d['id']]
        shape = row.get('shape') or {}
        head = shape.get('head')
        body = remove_lean_comments(d['body']).strip()
        form = None
        target = None
        if d['kind'] == 'alias':
            spelling = body.strip().split()[0] if body.strip() else ''
            matches = {r['target'] for r in data['references'] if r['module'] == d['module'] and d['start'] <= r['start'] < d['end'] and (r['target'] == spelling or r['target'].endswith('.' + spelling))}
            if len(matches) == 1:
                target = next(iter(matches))
                form = 'explicit_alias'
        simpa = re.match('^by\\s+simpa\\s+using\\s+([^\\s()]+)', body)
        if simpa and ';' not in body:
            spelling = simpa.group(1).removeprefix('_root_.')
            matches = {r['target'] for r in allrefs[d['id']] if r['target'] == spelling or r['target'].endswith('.' + spelling)}
            if len(matches) == 1:
                target = next(iter(matches))
                form = 'simpa_using'
        if not form and head and all((a != 'complex' for a in shape.get('args', []))):
            if re.match('^by\\s+exact\\s+', body) and ';' not in body:
                form = 'exact_application'
            elif not body.startswith('by') and (not re.search('\\b(let|match|if|where|calc|do)\\b', body)):
                spelling = body.lstrip('(').split()[0] if body else ''
                if body.startswith('fun '):
                    form = 'eta'
                elif spelling and (head == spelling or head.endswith('.' + spelling)):
                    form = 'direct_reference' if not shape.get('args') else 'direct_application'
            if form:
                target = head
        if not target or target == d['name']:
            continue
        targets = [r['target_module'] for r in allrefs[d['id']] if r['target'] == target]
        target_module = targets[0] if targets else next(iter(owners.get(target, ())), None)
        if target not in type_byname and target_module:
            external[target_module].add(target)
        wrappers.append(dict(id=d['id'], name=d['name'], module=d['module'], line=d['line'], target=target, target_module=target_module, form=form, proof_tokens=d['proof_tokens'], command_token_upper_bound=d['command_tokens'], source_use_count=d['source_use_count'], compiled_user_count=d['compiled_user_count'], decorated=d['decorated'], shape=shape))
    singles = []
    for d in ds:
        if not (d.get('theorem') and d['kind'] in ('lemma', 'theorem') and (not d['compound']) and (d['proof_tokens'] is not None)):
            continue
        usages = list(sourceuses[d['id']].values())
        if len(usages) == 1 and usages[0]['user_id'] is not None and (compiledusers[d['id']] == {usages[0]['user_id']}):
            u = usages[0]
            user = ds[u['user_id']]
            singles.append(dict(id=d['id'], name=d['name'], module=d['module'], line=d['line'], user_id=user['id'], user_name=user['name'], use_module=u['module'], use_line=None, position=u['position'], rebuild_fanout=fanout[u['module']], proof_tokens=d['proof_tokens'], command_tokens=d['command_tokens'], fold_header_token_upper_bound=max(0, d['command_tokens'] - d['proof_tokens']), decorated=d['decorated']))
    search = [pathlib.Path(data['root']) / '.lake/build/lib/lean'] + sorted((pathlib.Path(data['root']) / '.lake/packages').glob('*/.lake/build/lib/lean')) + [pathlib.Path(__import__('os').environ.get('PROOF_REDUCER_TOOLCHAINS', str(__import__('pathlib').Path.home()) + '/proof-reducer/work')) / ('lean-' + ('4.35.0' if project == 'grh' else '4.34.1') + '-darwin_aarch64/lib/lean')]
    requests = []
    missing = []
    for module, targets in sorted(external.items()):
        p = next((base / (module.replace('.', '/') + '.olean') for base in search if (base / (module.replace('.', '/') + '.olean')).exists()), None)
        if p:
            requests.append(dict(module=module, olean=str(p), names=sorted(targets)))
        else:
            missing.append(module)
    out = G / project
    dump(out / 'external-request.json', requests)
    dump(out / 'intermediate.json', dict(commands=ds, clusters=clusters, wrappers=wrappers, singles=singles, duplicate_savings=duplicate_savings, coverage=dict(source_commands=len(ds), compiled_records=len(records), normalized_source_commands=sum(('statement_hash' in x for x in info.values())), normalization_errors=[{'id': i, 'error': x['normalization_error']} for i, x in info.items() if 'normalization_error' in x], source_without_compiled_record=len(ds) - len(info), frozen_import_modules=len(graph), external_type_modules_missing=missing), input_sha256=hashlib.sha256((out / 'input.json').read_bytes()).hexdigest(), import_db=str(db)))
    sample = random.Random(20261205).sample(clusters, min(50, len(clusters)))
    rawreq = collections.defaultdict(set)
    for c in sample:
        for d in c['members']:
            rawreq[d['module']].add(d['name'])
    bymod = {m['module']: m for m in data['modules']}
    dump(out / 'alpha-sample.json', dict(seed=20261205, clusters=[c['id'] for c in sample]))
    dump(out / 'alpha-request.json', [dict(bymod[m], names=sorted(ns)) for m, ns in sorted(rawreq.items())])
    print(project, 'clusters', len(clusters), 'wrappers', len(wrappers), 'strict single-use', len(singles), 'external modules', len(requests), 'normalized', sum(('statement_hash' in x for x in info.values())), flush=True)
if __name__ == '__main__':
    load(sys.argv[1])
