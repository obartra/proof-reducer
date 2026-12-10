# Release export: machine-specific locations replaced with home/environment expressions.
import pathlib, json, os, time, hashlib, shutil, fcntl
G = pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/generated-g-1204')
S = G.parent
out = G / 'cleanup-2026-12-04-approved-f'
c = G / 'nonvanishing-generated-A3/A/candidate'
lock = (G / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
j = json.loads((G / 'nonvanishing-generated-A4-job.json').read_text())
assert j['status'] == 'failed' and j['exit_code'] == 2
assert json.loads((G / 'nonvanishing-generated-A4/checkpoint.json').read_text())['complete']
assert not (c.parent / 'published-workspace.json').exists()
assert not json.loads((out / 'retained-setup-reference-scan.json').read_text())['hits']
assert not json.loads((out / 'retained-setup-reference-scan.json').read_text())['links']
links = []
for root, ds, fs in os.walk(S, followlinks=False):
    p = pathlib.Path(root)
    depth = len(p.relative_to(S).parts)
    for n in ds + fs:
        q = p / n
        if q.is_symlink():
            v = str(q.resolve())
            assert not pathlib.Path(v).is_relative_to(c), str(q)
            links.append({'path': str(q), 'target': os.readlink(q), 'resolved': v})
    ds[:] = [n for n in ds if not n.startswith('.') and n not in {'OAI', 'Mathlib', 'Lib', 'New', 'candidate', 'work', 'result', 'source', 'stage1', 'native-helper-cache', 'evidence', 'node_modules'} and (depth < 7) and (not (p / n).is_symlink())]
assert (S / 'nonvanishing-current').resolve() == pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/relax-e-1203/nonvanishing-refined-recovery/A/candidate')
files = []
kept = []
for q in sorted((c / '.lake/build').rglob('*')):
    if not q.is_file():
        continue
    assert not q.is_symlink()
    row = {'path': str(q), 'size': q.stat().st_size}
    if q.name.endswith('.setup.json') or q.suffix in {'.olean', '.ilean', '.c', '.o', '.hash'}:
        files.append(row)
    elif q.suffix in ('.trace', '.log'):
        row['sha256'] = hashlib.sha256(q.read_bytes()).hexdigest()
        kept.append(row)
    else:
        raise RuntimeError('Unexpected payload ' + str(q))
records = []
for run in (G / 'nonvanishing-generated-A3', G / 'nonvanishing-generated-A4'):
    for root, ds, fs in os.walk(run, followlinks=False):
        ds[:] = [d for d in ds if d != 'candidate' and (not (pathlib.Path(root) / d).is_symlink())]
        for n in fs:
            q = pathlib.Path(root) / n
            if q.is_symlink():
                continue
            records.append({'path': str(q), 'size': q.stat().st_size, 'sha256': hashlib.sha256(q.read_bytes()).hexdigest()})
manifest = {'workspace': str(c), 'erase_exact_files': files, 'keep_build_records': kept, 'keep_run_records': records, 'current_links': links, 'keep_cache_trees': [str(c / '.lake/packages'), str(c / '.lake/config')], 'authority': 'Latest explicit user conditional A3 workspace erase: no current or retained result/setup/link points to it; A4 now stopped/unpublished. Prior 50-result setup scan is negative and aliases unchanged.'}
mp = out / 'nonvanishing-generated-A3-after-stop-manifest.json'
assert not mp.exists()
mp.write_text(json.dumps(manifest, indent=2) + '\n')
r = {'status': 'erasing', 'workspace': str(c), 'started_at': time.time(), 'free_before': shutil.disk_usage(G).free, 'erased_files': 0, 'erased_logical_bytes': 0, 'manifest': str(mp), 'A4_status': j['status'], 'current_references': 0}
rp = out / 'nonvanishing-generated-A3-after-stop-erase-receipt.json'
assert not rp.exists()
rp.write_text(json.dumps(r, indent=2) + '\n')
print('BEFORE', r['free_before'], flush=True)
for row in files:
    pathlib.Path(row['path']).unlink()
    r['erased_files'] += 1
    r['erased_logical_bytes'] += row['size']
for row in kept + records:
    q = pathlib.Path(row['path'])
    assert q.stat().st_size == row['size'] and hashlib.sha256(q.read_bytes()).hexdigest() == row['sha256']
r.update(status='complete', ended_at=time.time(), free_after=shutil.disk_usage(G).free, records_verified_unchanged=True)
r['host_free_change_bytes'] = r['free_after'] - r['free_before']
rp.write_text(json.dumps(r, indent=2) + '\n')
print(json.dumps(r), flush=True)
(G / 'nonvanishing-generated-A3/A/active-retry-ended-receipt.json').write_text(json.dumps({'at': time.time(), 'A4_job': str(G / 'nonvanishing-generated-A4-job.json'), 'A4_status': j['status'], 'workspace_build_state_erased': str(rp), 'old_active_marker_is_historical': True}, indent=2) + '\n')
