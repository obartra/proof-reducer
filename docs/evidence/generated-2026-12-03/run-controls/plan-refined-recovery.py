# Release export: machine-specific locations replaced with home/environment expressions.
import json, gzip, sys, time
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated')
F = Path(__file__).parent
sys.path.insert(0, str(R))
from stage1.reference_relax import relax
from stage1.reference_batches import BatchPlanner, inventory_recovery
from stage1.sweep import edits_from
from stage1.runtime import sha
r = json.load(gzip.open(str(__import__('pathlib').Path.home()) + '/stage1-runs/reference-1202/nonvanishing-reference-v9/references.json.gz', 'rt'))
m = json.load(gzip.open(Path(r['inputs']['original_classification']) / 'classification.json.gz', 'rt'))
prior = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/finish-a-1203/nonvanishing-recovered-a')
plan = json.loads((prior / 'plan.json').read_text())
fixed = edits_from(plan['edits'])
selection = json.loads((F / 'nonvanishing-recovery-proposal-ids.json').read_text())
ref, ids, receipt = relax(r, m, fixed, allowed_ids=selection['command_ids'])
spans = {(c['module'], c['start'], c['end']): c['command_id'] for c in ref['commands']}
edits = edits_from(m['edits'])
cmdids = {e: spans[e.module, e.start, e.end] for e in edits}
extra = [e for e in edits if cmdids[e] in ids]
absent = {c['id'] for c in m['commands'] if any((e.module in c['aliases'] and e.start <= c['start'] and (c['end'] <= e.end) for e in fixed))}
base = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/overnight-1201/nonvanishing-closure-retained')
identity = json.loads((F / 'nonvanishing-tested-recovery/identity.json').read_text())
rejected, recovery = inventory_recovery(F / 'nonvanishing-tested-recovery', identity, sha(Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/reference-1202/nonvanishing-reference-v9/references.json.gz')), plan, extra, cmdids, ref['references'], absent)
index = [row for row in json.loads((base / 'provenance.json').read_text())['modules'] if row.get('compiled_inventory') != 'unavailable']
root = (prior / 'result').resolve()
paths = {c['module']: root / c['path'] for c in m['commands']}
for row in index:
    if row['module'] not in paths:
        ps = [root / folder / (row['module'].replace('.', '/') + '.lean') for folder in ('', 'src', 'lean')]
        ps = [p for p in ps if p.is_file()]
        assert len(ps) == 1
        paths[row['module']] = ps[0]
planner = BatchPlanner(index, root, paths)
es, basis = planner.choose(extra, cmdids, ref['references'], 10000000000, 2924, excluded=rejected, absent=absent)
result = dict(recovery=recovery, forecast=basis, retry_ids=sorted((cmdids[e] for e in es)))
(F / 'nonvanishing-refined-recovery-plan.json').write_text(json.dumps(result, indent=2))
print(json.dumps(dict(direct=recovery['directly_retained_commands'], retained=recovery['retained_commands'], retry=recovery['retry_commands'], forecast={k: v for k, v in basis.items() if k != 'skipped_module_groups'})))
