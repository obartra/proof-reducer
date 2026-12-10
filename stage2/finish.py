# Release export: machine-specific locations replaced with home/environment expressions.
"""Independent alpha checks, savings accounting, complete category ledgers."""
import os
import collections, copy, gzip, hashlib, json, pathlib, re, statistics, sys
sys.setrecursionlimit(30000)
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
from stage2.vendor.alpha import equivalent
G = pathlib.Path(os.environ.get('STAGE2_RUN_ROOT', str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205'))

def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()

def gz(p, x):
    assert not p.exists()
    with gzip.open(p, 'wt', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False)

def finish(project):
    p = G / project
    d = json.loads((p / 'intermediate.json').read_text())
    ds = d['commands']
    source_meta = {x['name']: {'statement_hash': x.get('statement_hash'), 'kind': x.get('compiled_kind')} for x in ds}
    external = {}
    unresolved = []
    for f in (p / 'external').glob('*.jsonl'):
        for line in f.open():
            r = json.loads(line)
            if 'name' not in r:
                continue
            external[r['name']] = {'statement_hash': digest(r['normalized']) if 'normalized' in r else None, 'kind': r['kind']}
            if 'normalization_error' in r:
                unresolved.append({'name': r['name'], 'error': r['normalization_error']})
    meta = {**source_meta, **external}
    wrappers = []
    excluded = collections.Counter()
    W = {}
    easyW = {}
    for w in d['wrappers']:
        target = meta.get(w['target'], {})
        kind = target.get('kind')
        if kind == 'generated_or_inductive':
            excluded['constructor_or_recursor'] += 1
            continue
        decl = ds[w['id']]
        sh = w['shape']
        identity_eta = sh.get('args') == [{'bvar': i} for i in reversed(range(sh.get('arity', 0)))]
        eq = 'unresolved'
        if target.get('statement_hash'):
            eq = 'identical' if decl['statement_hash'] == target['statement_hash'] else 'specialization' if sh.get('head') == w['target'] and sh.get('args') and all((x != 'complex' for x in sh['args'])) else 'other'
        w.update(statement_equality=eq, identity_eta=identity_eta, target_kind=kind, command_group=[decl['path'], decl['start'], decl['end']])
        wrappers.append(w)
        W[w['id']] = w['command_token_upper_bound']
        if eq == 'identical' and (not w['decorated']) and (not decl['compound']) and (decl.get('theorem') or identity_eta) and (not decl['compiled_unmapped_users']):
            easyW[w['id']] = w['command_token_upper_bound']
    groups = collections.defaultdict(list)
    for x in ds:
        groups[x['path'], x['start'], x['end']].append(x['id'])
    for ids in groups.values():
        if len(ids) > 1:
            total = max((W.get(i, 0) for i in ids), default=0) if all((i in W for i in ids)) else 0
            for i in ids:
                W.pop(i, None)
                easyW.pop(i, None)
            if total:
                W[min(ids)] = total
    clusters = d['clusters']
    D = {}
    Dready = {int(k): v for k, v in d['duplicate_savings'].items()}
    Dmembers = set()
    for c in clusters:
        Dmembers.update((m['id'] for m in c['members']))
        for m in c['members']:
            if m['id'] != c['shortest']:
                D[m['id']] = m['proof_tokens']
    singles = d['singles']
    S = {x['id']: x['fold_header_token_upper_bound'] for x in singles}
    easyS = {x['id']: x['fold_header_token_upper_bound'] for x in singles if not x['decorated'] and x['position'] == 'body'}
    for x in singles:
        x['user_declaration_line'] = ds[x['user_id']]['line']
    memberships = {'D': Dmembers, 'W': {w['id'] for w in wrappers}, 'S': {s['id'] for s in singles}}
    cells = collections.Counter()
    union = {}
    ledger = []
    for i in set().union(*memberships.values()):
        mask = ''.join((k for k in ('D', 'W', 'S') if i in memberships[k]))
        cells[mask] += 1
        budgets = {'D': D.get(i, 0), 'W': W.get(i, 0), 'S': S.get(i, 0)}
        union[i] = max(budgets.values())
        ledger.append(dict(id=i, name=ds[i]['name'], module=ds[i]['module'], membership=mask, budgets=budgets, one_transform_budget=union[i]))
    union_total = sum((max((union.get(i, 0) for i in ids), default=0) for ids in groups.values()))
    easy = {'W': easyW, 'D': Dready, 'S': easyS}
    running = {}
    marginal = []
    for category in ('W', 'D', 'S'):
        old = sum(running.values())
        for i, v in easy[category].items():
            running[i] = max(running.get(i, 0), v)
        marginal.append({'category': category, 'marginal_tokens': sum(running.values()) - old, 'cumulative_tokens': sum(running.values())})
    raw = {}
    for f in (p / 'alpha').glob('*.jsonl'):
        for line in f.open():
            x = json.loads(line)
            if 'raw' in x:
                raw[x['module'], x['name']] = x['raw']
    sample = json.loads((p / 'alpha-sample.json').read_text())
    checks = []
    negative = 0
    for cid in sample['clusters']:
        c = clusters[cid]
        m = c['members'][0]
        a = raw[m['module'], m['name']]
        comparisons = []
        for other in c['members'][1:]:
            b = raw[other['module'], other['name']]
            ok = equivalent(a, b)
            comparisons.append({'left': m['name'], 'right': other['name'], 'equivalent': ok})
            assert ok, comparisons[-1]
        bad = copy.deepcopy(a)
        bad['body'] = ['const', ['str', ['anonymous'], 'Stage2NegativeControl'], []]
        assert not equivalent(a, bad)
        negative += 1
        checks.append({'cluster': cid, 'members': len(c['members']), 'comparisons': comparisons, 'agreed': True})
    alpha = dict(seed=sample['seed'], clusters_checked=len(checks), clusters_agreed=len(checks), member_comparisons=sum((len(c['comparisons']) for c in checks)), negative_controls=negative, disagreements=0, checker_sha256=hashlib.sha256((R / 'stage2/vendor/alpha.py').read_bytes()).hexdigest(), checks=checks)
    out = p / 'final'
    out.mkdir(exist_ok=True)
    for n, obj in [('duplicates', clusters), ('wrappers', wrappers), ('single-use', singles), ('overlap', ledger), ('alpha-checks', alpha)]:
        gz(out / (n + '.json.gz'), obj)
    requested = {(m['module'], m['name']): c['id'] for c in clusters for m in c['members']}
    seen = set()
    requested_names = {n for m, n in requested}
    name_re = re.compile('"name":"((?:\\\\.|[^"\\\\])*)"')
    with gzip.open(out / 'duplicate-normalized-statements.jsonl.gz', 'wt') as h:
        for folder in ('compiled', 'additional', 'aliases'):
            for f in sorted((p / folder).glob('*.jsonl')):
                for line in f.open():
                    match = name_re.search(line)
                    if not match:
                        continue
                    name = json.loads('"' + match.group(1) + '"')
                    if name not in requested_names:
                        continue
                    x = json.loads(line)
                    key = (x['module'], x['name'])
                    if key not in requested or 'normalized' not in x:
                        continue
                    cid = requested[key]
                    assert digest(x['normalized']) == clusters[cid]['statement_hash']
                    seen.add(key)
                    h.write(json.dumps(dict(cluster=cid, module=key[0], name=key[1], normalized=x['normalized']), ensure_ascii=False) + '\n')
    assert seen == set(requested), (len(seen), len(requested))
    summary = dict(project=project, coverage=d['coverage'], duplicate_clusters=len(clusters), duplicate_members=len(Dmembers), duplicate_proof_token_upper_bound=sum((c['proof_token_upper_bound'] for c in clusters)), duplicate_cluster_dependent_shortest=sum((c['shortest_depends_on_cluster'] for c in clusters)), duplicate_existing_import_host_clusters=sum((c['existing_import_host'] is not None for c in clusters)), duplicate_ready_alias_bound=sum(Dready.values()), wrappers=len(wrappers), wrapper_classes=dict(collections.Counter((w['statement_equality'] for w in wrappers))), wrapper_forms=dict(collections.Counter((w['form'] for w in wrappers))), wrapper_command_token_upper_bound=sum(W.values()), wrapper_simple_candidates=len(easyW), wrapper_simple_tokens=sum(easyW.values()), wrapper_excluded=dict(excluded), single_use_lemmas=len(singles), single_use_header_token_upper_bound=sum(S.values()), single_body_undecorated=len(easyS), single_body_undecorated_header_tokens=sum(easyS.values()), fanout=dict(min=min((x['rebuild_fanout'] for x in singles)), median=statistics.median((x['rebuild_fanout'] for x in singles)), max=max((x['rebuild_fanout'] for x in singles))), overlap=dict(cells), category_sum_tokens=sum(D.values()) + sum(W.values()) + sum(S.values()), one_transform_per_command_union_tokens=union_total, duplicate_budget_removed=sum(D.values()) + sum(W.values()) + sum(S.values()) - union_total, ready_order_W_D_S=marginal, alpha={k: v for k, v in alpha.items() if k != 'checks'}, external_normalization_errors=unresolved)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k not in ('coverage', 'alpha')}, indent=2), flush=True)
if __name__ == '__main__':
    finish(sys.argv[1])
