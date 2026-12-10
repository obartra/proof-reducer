# Release export: machine-specific locations replaced with home/environment expressions.
import datetime, gzip, hashlib, json, math, shutil, time
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
G = Path(__file__).parent
out = R / 'docs/evidence/generated-audit-2026-12-04/validation'
out.mkdir(parents=True, exist_ok=False)
files = [*G.glob('ci-run-*.json'), *G.glob('ci-run-*.log'), G / 'policy-preflight.json', G / 'retained-pipeline-g-434-v2-job.json', G / 'retained-pipeline-g-434-v2-sources.json', G / 'retained-pipeline-g-434-v2.log', G / 'retained-pipeline-g-434-v2-launch.json', G / 'retained-pipeline-g-434.log', G / 'retained-pipeline-g-434-job.json', G / 'retained-tiny-audit-434-job.json', G / 'retained-tiny-audit-434.log']
for src in [Path('/tmp/stage1-g-native.log'), Path('/tmp/stage1-g-pure-final2.log')]:
    if src.exists():
        files.append(src)
manifest = []
for p in files:
    if not p.exists():
        continue
    target = out / p.name
    if p.suffix == '.log':
        target = target.with_suffix('.log.gz')
        with p.open('rb') as f, gzip.open(target, 'wb') as d:
            shutil.copyfileobj(f, d)
    else:
        shutil.copy2(p, target)
    manifest.append(dict(source=str(p), target=target.name, source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(), archive_sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
fixture_roots = list(Path(str(__import__('pathlib').Path(__import__('tempfile').gettempdir()) / 'T')).glob('stage1-generated-audit-*'))
for root in fixture_roots:
    if not (root / 'generated-change-provenance.json').exists():
        continue
    dest = out / root.name
    dest.mkdir()
    for p in root.rglob('*'):
        if p.is_file() and (not p.is_symlink()) and ('.lake' not in p.relative_to(root).parts):
            target = dest / p.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            manifest.append(dict(source=str(p), target=str(target.relative_to(out)), source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(), archive_sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
root = G / 'native-temp'
dest = out / 'retained-pipeline'
dest.mkdir()
for p in root.rglob('*'):
    if p.is_file() and (not p.is_symlink()) and ('.lake' not in p.relative_to(root).parts):
        relative = p.relative_to(root)
        if 'generated-audit-retry' not in relative.parts and 'audit-reload-evidence' not in relative.parts:
            continue
        target = dest / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        manifest.append(dict(source=str(p), target=str(target.relative_to(out)), source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(), archive_sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
ci = []
for path in G.glob('ci-run-*.json'):
    run = json.loads(path.read_text())
    rows = []
    for job in run['jobs']:
        if job['startedAt'].startswith('0001') or job['completedAt'].startswith('0001'):
            continue
        t = lambda s: datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))
        seconds = (t(job['completedAt']) - t(job['startedAt'])).total_seconds()
        rows.append(dict(name=job['name'], conclusion=job['conclusion'], seconds=seconds, rounded_minutes=math.ceil(seconds / 60)))
    ci.append(dict(run=path.name, head=run['headSha'], conclusion=run['conclusion'], url=run['url'], jobs=rows))
(out / 'archive-manifest.json').write_text(json.dumps(dict(at=time.time(), files=manifest, ci=ci, total_seconds=sum((j['seconds'] for r in ci for j in r['jobs'])), total_rounded_runner_minutes=sum((j['rounded_minutes'] for r in ci for j in r['jobs'])), configured_timeout_cap_minutes=26, cost_usd=0), indent=2) + '\n')
print('archived', len(manifest), 'files;', sum((j['rounded_minutes'] for r in ci for j in r['jobs'])), 'rounded CI minutes')
