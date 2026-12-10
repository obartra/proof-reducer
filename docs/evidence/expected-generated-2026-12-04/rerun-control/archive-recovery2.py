# Release export: machine-specific locations replaced with home/environment expressions.
"""Archive stopped recovery evidence without changing any input or payload."""
import gzip, json, shutil, sys
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-expected-generated')
sys.path.insert(0, str(R))
from stage1.runtime import Runner, sha, atomic
F = Path(__file__).parent
name = 'nonvanishing-expected-A-recovery2'
run = F / name
out = R / 'docs/evidence/expected-generated-2026-12-04/nonvanishing' / name / 'failure-evidence'
assert not out.exists()
out.mkdir(parents=True)
runner = Runner(out, 600, minimum_free=15000000000)
files = []
paths = list((run / 'evidence').glob('inventory-*-expected.json')) + list((run / 'evidence').glob('inventory-diff-*.json')) + list((run / 'evidence').glob('failed-artifact-cleanup-*.json')) + list(run.rglob('cleanup-candidate.json')) + [p for p in (run / 'evidence').glob('*-index.json') if len(p.name.split('-')[0]) <= 8] + list(F.glob(name + '-trial-*-inventory-analysis.json'))
for p in paths:
    runner.admit('archive-stopped-recovery', out, p.stat().st_size + 65536, basis='uncompressed immutable artifact bytes plus metadata')
    dest = out / (p.name + '.gz')
    with p.open('rb') as src, gzip.open(dest, 'wb') as dst:
        shutil.copyfileobj(src, dst)
    files.append(dict(source=str(p), source_sha256=sha(p), source_bytes=p.stat().st_size, archive=dest.name, archive_sha256=sha(dest), archive_bytes=dest.stat().st_size))
atomic(out / 'manifest.json', dict(files=files, source_run=str(run), scope='Failed unpublished candidate only; no proof trust assigned.'))
control = R / 'docs/evidence/expected-generated-2026-12-04/rerun-control'
assert not control.exists()
control.mkdir()
items = []
for p in [F / 'block-policy.json', F / 'run-reference.py', F / 'collect-result.py', F / 'analyze-failure.py', F / 'archive-reruns.py', F / 'archive-recovery2.py', F / 'recovery-forecast-v2.py', F / 'rerun-cleanup-host-free-summary.json', F / 'nonvanishing-next-recovery-forecast-v2.json', F / 'grh-next-recovery-forecast-v2.json', F / 'nonvanishing-first-compiled-proposal-ids.json', F / 'nonvanishing-first-compiled-proposal-ids-v2.json', F / 'nonvanishing-recovery2-pre-result-hypothesis.json', F / 'nonvanishing-expected-A-recovery1-job.json', F / 'nonvanishing-expected-A-recovery1-spec.json', F / 'nonvanishing-expected-A-recovery1.log', F / 'nonvanishing-expected-A-recovery1-source-reference.json']:
    runner.admit('archive-control-evidence', control, p.stat().st_size + 65536, basis='immutable control artifact bytes plus metadata')
    dest = control / p.name
    shutil.copy2(p, dest)
    items.append(dict(source=str(p), archive=dest.name, sha256=sha(dest)))
atomic(control / 'manifest.json', dict(files=items, notes=['All copied controls are stopped or immutable. Current handoff/job progress is separate.', 'Invalid schema-less proposal and failed-start log are preserved; v2 adds schema1 only.', 'v2 forecasts use explicit floor/reserve/margin constants; earlier unused GRH template forecast had a corrupted whole-required field and is excluded here.', 'Current product source is unchanged from fa402cd; no new CI run.']))
print('Archived stopped recovery and immutable controls', len(files), len(items))
