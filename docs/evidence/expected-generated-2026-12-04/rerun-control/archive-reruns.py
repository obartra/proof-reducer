# Release export: machine-specific locations replaced with home/environment expressions.
"""Copy immutable failure evidence to the repository; never build or erase."""
import gzip, json, shutil, sys
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-expected-generated')
sys.path.insert(0, str(R))
from stage1.runtime import Runner, sha, atomic
F = Path(__file__).parent
for project, name in [('nonvanishing', 'nonvanishing-expected-A-resume1'), ('grh', 'grh-expected-A-resume1')]:
    run = F / name
    out = R / 'docs/evidence/expected-generated-2026-12-04' / project / name / 'failure-evidence'
    assert not out.exists()
    out.mkdir(parents=True)
    runner = Runner(out, 600, minimum_free=15000000000)
    files = []
    paths = list((run / 'evidence').glob('inventory-*-expected.json')) + list((run / 'evidence').glob('inventory-diff-*.json')) + list((run / 'evidence').glob('failed-artifact-cleanup-*.json')) + list(run.rglob('cleanup-candidate.json'))
    paths += [p for p in (run / 'evidence').glob('*-index.json') if len(p.name.split('-')[0]) <= 8]
    paths += list(F.glob(name + '-trial-*-inventory-analysis.json'))
    for p in paths:
        runner.admit('archive-failure-evidence', out, p.stat().st_size + 65536, basis='uncompressed immutable artifact bytes plus metadata')
        dest = out / (p.name + '.gz')
        with p.open('rb') as src, gzip.open(dest, 'wb') as dst:
            shutil.copyfileobj(src, dst)
        files.append(dict(source=str(p), source_sha256=sha(p), source_bytes=p.stat().st_size, archive=dest.name, archive_sha256=sha(dest), archive_bytes=dest.stat().st_size))
    atomic(out / 'manifest.json', dict(files=files, source_run=str(run), scope='Pre-build allowances, actual parsed inventories, rejected differences, read-only analysis and failed-scratch erasure manifests; no trust is assigned to failed candidates.'))
    print(name, len(files), 'immutable failure artifacts archived', flush=True)
