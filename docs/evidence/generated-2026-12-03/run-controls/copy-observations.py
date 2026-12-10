# Release export: machine-specific locations replaced with home/environment expressions.
import json, time, hashlib, shutil
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated')
F = Path(__file__).parent
rows = []
out = R / 'docs/evidence/generated-2026-12-03/candidate-copy-observations'
out.mkdir(exist_ok=False)
for name in ['nonvanishing-new-a', 'nonvanishing-tested-recovery', 'nonvanishing-refined-recovery', 'grh-new-a', 'nonvanishing-retained-a', 'nonvanishing-lexical-small']:
    run = F / name
    admissions = []
    for p in (run / 'evidence').glob('*space-admission.json'):
        j = json.loads(p.read_text())
        if j['step'] == 'copy-candidate-workspace':
            admissions.append((p, j))
    assert len(admissions) == 1, (name, len(admissions))
    p, j = admissions[0]
    clone = run / 'A/clone.json'
    row = dict(run=name, admitted=j['admitted'], budget_bytes=j['growth_budget_bytes'], basis=j['basis'], free_before_bytes=j['free_bytes'], required_bytes=j['required_bytes'], admission_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    folder = out / name
    folder.mkdir()
    shutil.copy2(p, folder / 'admission.json')
    if clone.exists():
        data = json.loads(clone.read_text())
        row.update(free_after_bytes=data['free_after'], observed_host_delta_bytes=j['free_bytes'] - data['free_after'], copy_methods=data['receipt'])
        shutil.copy2(clone, folder / 'clone.json')
    else:
        row['copy_started'] = False
    rows.append(row)
report = dict(at=time.time(), rows=rows, note='Observed host deltas include concurrent activity and APFS deferred/shared allocation; not exclusive physical bytes or summed folder allocation. No payload cap.')
p = F / 'candidate-copy-observations.json'
assert not p.exists()
p.write_text(json.dumps(report, indent=2))
(out / 'summary.json').write_bytes(p.read_bytes())
print(json.dumps(rows))
