# Release export: machine-specific locations replaced with home/environment expressions.
"""Read-only initial PR G admission; no old generated-failure holds."""
import gzip, json, shutil, sys, time
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
sys.path.insert(0, str(R))
from stage1.reference_batches import BatchPlanner
from stage1.reference_relax import relax
from stage1.sweep import edits_from
from stage1.runtime import copy_budget, sha
G = Path(__file__).parent
B = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs')
base = B / 'overnight-1201/nonvanishing-closure-retained'
prior = B / 'relax-e-1203/nonvanishing-refined-recovery'
refdir = B / 'reference-1202/nonvanishing-reference-v9'
mapdir = B / 'sweep-1202/nonvanishing-classification-v9'
original = json.load(gzip.open(refdir / 'references.json.gz', 'rt'))
mapping = json.load(gzip.open(mapdir / 'classification.json.gz', 'rt'))
fixed = edits_from(json.loads((prior / 'plan.json').read_text())['edits'])
ref, ids, receipt = relax(original, mapping, fixed, all_relaxed_a=True)
spans = {(c['module'], c['start'], c['end']): c['id'] for c in mapping['commands']}
extra = [e for e in edits_from(mapping['edits']) if spans[e.module, e.start, e.end] in ids]
command_ids = {e: spans[e.module, e.start, e.end] for e in extra}
absent = {r['command_id'] for r in ref['commands'] if r['already_removed']}
absent.update((c['id'] for c in mapping['commands'] if any((e.module in c['aliases'] and e.start <= c['start'] and (c['end'] <= e.end) for e in fixed))))
index = [r for r in json.loads((base / 'provenance.json').read_text())['modules'] if r.get('compiled_inventory') != 'unavailable']
work = (prior / 'result').resolve()
paths = {alias: work / c['path'] for c in mapping['commands'] for alias in c['aliases']}
for row in index:
    m = row['module']
    if m not in paths:
        paths[m] = work / (m.replace('.', '/') + '.lean')
    assert paths[m].is_file(), m
planner = BatchPlanner(index, work, paths)
free = shutil.disk_usage(G).free
margin = 1500000000
full = planner.estimate(extra)
batch, forecast = planner.choose(extra, command_ids, ref['references'], free - 26000000000 - margin, 2924, absent=absent)
copy, basis = copy_budget(work, clone=True)
result = dict(at=time.time(), free_bytes=free, proposed=receipt['proposed'], copy_bytes=copy, copy_basis=basis, copy_required_bytes=26000000000 + copy, copy_shortfall_bytes=max(0, 26000000000 + copy - free + 1), full_estimate=full, full_required_bytes=26000000000 + margin + full['prospective_growth_bytes'], batch_forecast={k: v for k, v in forecast.items() if k != 'skipped_module_groups'}, batch_command_ids=sorted((command_ids[e] for e in batch)), reference_sha256=sha(refdir / 'references.json.gz'), mapping_sha256=sha(mapdir / 'classification.json.gz'), read_only=True, no_candidate_created=True)
path = G / ('admission-forecast-' + str(time.time_ns()) + '.json')
path.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k != 'batch_command_ids'}, indent=2))
