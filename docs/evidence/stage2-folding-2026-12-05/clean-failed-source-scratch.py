# Release export: machine-specific locations replaced with home/environment expressions.
import gzip, hashlib, json, pathlib, shutil, time
from stage1.runtime import atomic
from stage2.transaction import G, M, load
from stage2.prepare import snapshot
projects = {p: load(M / p / 'input.json') for p in ('nonvanishing', 'grh')}
kept = [pathlib.Path(d['root']) for d in projects.values()]
for p in projects:
    for f in (G / p).glob('*/status.json'):
        if load(f).get('published'):
            kept.append(f.parent / 'candidate')
before_states = {str(p): snapshot(p) for p in kept}
targets = []
skipped = []
for project, data in projects.items():
    root = pathlib.Path(data['root'])
    relative = [str(pathlib.Path(m['source']).relative_to(root)) for m in data['modules']]
    for state in (G / project).glob('*/status.json'):
        trial = state.parent
        candidate = trial / 'candidate'
        status = load(state)
        if status.get('published') or 'finished' not in status or (not (trial / 'cleaned.json').exists()) or (not candidate.exists()):
            continue
        if any((k.resolve().is_relative_to(candidate) for k in kept)):
            raise ValueError('kept input/result resolves into failed candidate')
        if any((a.resolve().is_relative_to(candidate) for a in pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs').glob('*-current'))):
            raise ValueError('current alias into failed candidate')
        expected = load(trial / 'source-plan.json')['after'] if (trial / 'source-plan.json').exists() else {str(pathlib.Path(m['source']).relative_to(root)): m['source_sha256'] for m in data['modules']}
        for name in relative:
            p = candidate / name
            if not p.exists():
                continue
            if p.is_symlink() or p.suffix != '.lean' or any((v in ('.lake', '.git', 'evidence', 'receipts', 'logs', 'cache', 'provenance') for v in p.relative_to(candidate).parts)):
                raise ValueError('not disposable root source payload')
            actual = hashlib.sha256(p.read_bytes()).hexdigest()
            if actual != expected.get(name):
                skipped.append(dict(path=str(p), reason='does not match frozen source manifest'))
                continue
            targets.append(dict(path=str(p), trial=str(trial), sha256=actual, bytes=p.stat().st_size))
manifest = G / 'failed-source-scratch-erase-manifest.json.gz'
with gzip.open(manifest, 'xt') as f:
    json.dump(dict(at=time.time(), scope='tool-generated root .lean copies of finished unpublished failed candidates; reconstructible from retained S1 sources and frozen exact plans', files=targets, skipped=skipped), f)
ledger = []
overall = shutil.disk_usage(G).free
for trial in sorted({r['trial'] for r in targets}):
    rows = [r for r in targets if r['trial'] == trial]
    before = shutil.disk_usage(G).free
    for row in rows:
        p = pathlib.Path(row['path'])
        if hashlib.sha256(p.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('scratch changed before erase')
        p.unlink()
    dirs = {p for r in rows for p in pathlib.Path(r['path']).parents if p != pathlib.Path(trial) / 'candidate' and p.is_relative_to(pathlib.Path(trial) / 'candidate')}
    for p in sorted(dirs, key=lambda p: len(p.parts), reverse=True):
        if p.exists() and (not any(p.iterdir())):
            p.rmdir()
    after = shutil.disk_usage(G).free
    row = dict(trial=trial, files=len(rows), logical_bytes=sum((r['bytes'] for r in rows)), host_free_before=before, host_free_after=after, measured_delta=after - before, manifest=str(manifest))
    ledger.append(row)
    atomic(pathlib.Path(trial) / 'source-scratch-cleaned.json', row)
    print(json.dumps(row), flush=True)
for p in kept:
    if snapshot(p) != before_states[str(p)]:
        raise ValueError('kept result/input changed during scratch cleanup')
atomic(G / 'failed-source-scratch-cleanup.json', dict(at=time.time(), host_free_before=overall, host_free_after=shutil.disk_usage(G).free, items=ledger, kept_inputs_unchanged=True, manifest=str(manifest)))
