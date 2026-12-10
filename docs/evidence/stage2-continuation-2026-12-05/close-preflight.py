# Release export: machine-specific locations replaced with home/environment expressions.
import json, pathlib, shutil, time, hashlib, gzip, collections
from stage1.runtime import atomic, copy_budget, sha
from stage2.transaction import Transaction, G, M, load
from stage1.reference_batches import BatchPlanner
from stage2.scheduling import admission_prefixes
from stage2.prepare import snapshot
C = G.parent / 'continue-s2-1205'
x = load(C / 'admission-preflight.json')
pool = load(C / 'nonvanishing-source-refresh/source-selection.json')['plans']
first = [next((p for p in pool if p['lemma'] == i)) for i in x['batches'][0]['lemma_ids']]
t = Transaction.__new__(Transaction)
t.original = pathlib.Path(load(M / 'nonvanishing/input.json')['root'])
t.data = load(M / 'nonvanishing/input.json')
t.index = [dict(module=m['module'], imports=m['imports']) for m in t.data['modules']]
t.paths = {m['module']: pathlib.Path(m['source']) for m in t.data['modules']}
t.seed_root = pathlib.Path(x['seed']) / 'candidate'
accepted = load(pathlib.Path(x['seed']) / 'source-plan.json')['changes']
t.seed_changes = {p['lemma']: p for p in accepted}
t.byname = collections.defaultdict(set)
t.planner = BatchPlanner(t.index, t.seed_root, {m: t.seed_root / p.relative_to(t.original) for m, p in t.paths.items()})
t.setup_bound = None
t.setup_bytes = {m: (t.original / '.lake/build/ir' / (m.replace('.', '/') + '.setup.json')).stat().st_size for m in t.paths}
t.all_setup = sum(t.setup_bytes.values())
t.setup_calibration = {'trial': x['seed']}
clone, _ = copy_budget(t.seed_root, clone=True)
rows = []
for stop in admission_prefixes(first):
    estimate = t.estimate(accepted + first[:stop], C / 'scale-resume/candidate')
    free = shutil.disk_usage(G).free
    need = max(26000000000 + estimate['prospective_growth_bytes'] + 1500000000, 26000000000 + clone)
    rows.append(dict(commands=stop, required_free=need, actual_free=free, shortfall=max(0, need - free), admitted=free > need, affected=estimate['affected_modules_upper_bound']))
result = dict(at=time.time(), prefixes=rows, smallest=min(rows, key=lambda r: r['required_free']), wrappers_min=min(x['wrappers'], key=lambda r: r['required_free']), free_after=shutil.disk_usage(G).free)
result['wrappers_min'] = dict(result['wrappers_min'], actual_free=result['free_after'], shortfall=max(0, result['wrappers_min']['required_free'] - result['free_after']))
protected = []
for project in ('nonvanishing', 'grh'):
    data = load(M / project / 'input.json')
    root = pathlib.Path(data['root'])
    before = load(G / project / 'retained-before-state.json')
    actual = snapshot(root)
    if actual != before:
        raise RuntimeError('retained S1 snapshot changed: ' + project)
    with gzip.open(pathlib.Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage2-folding/docs/evidence/stage2-measure-2026-12-05') / (project + '-artifact-bindings.json.gz'), 'rt') as f:
        bindings = json.load(f)
    for m in bindings['source_modules']:
        for a in m['compiled']:
            if sha(pathlib.Path(a['path'])) != a['sha256']:
                raise RuntimeError('S1 compiled hash changed')
    protected.append(dict(project=project, current=str((pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs') / (project + '-current')).resolve()), root=str(root), snapshot_unchanged=True, compiled_modules_authenticated=len(bindings['source_modules'])))
for p in G.glob('*/*/status.json'):
    state = load(p)
    if state.get('published'):
        publication = load(p.parent / 'publication.json')
        for key, file in [('gate_sha256', 'gate.json'), ('source_plan_sha256', 'source-plan.json'), ('inventory_check_sha256', 'inventory-check.json'), ('contexts_sha256', 'contexts.json'), ('wrapper_bindings_sha256', 'wrapper-bindings.json')]:
            if key in publication and sha(p.parent / file) != publication[key]:
                raise RuntimeError('publication receipt changed')
        if not (p.parent / 'candidate/.lake/build').is_dir():
            raise RuntimeError('published build missing')
        protected.append(dict(published=str(p.parent), publication_unchanged=True))
    elif not state.get('finished') or (p.parent / 'candidate').exists():
        raise RuntimeError('unpublished workspace remains: ' + str(p))
result['protected'] = protected
result['free_after'] = shutil.disk_usage(G).free
atomic(C / 'closing-preflight.json', result)
print(json.dumps(result), flush=True)
