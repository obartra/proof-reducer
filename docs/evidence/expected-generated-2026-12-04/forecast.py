# Release export: machine-specific locations replaced with home/environment expressions.
import json, gzip, shutil, time, sys
from pathlib import Path
sys.path.insert(0, str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-expected-generated')
from stage1.reference_batches import BatchPlanner
from stage1.sweep import edits_from
from stage1.retained import load_retained
from stage1.runtime import copy_budget
F = Path(__file__).parent
B = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs')
rows = {}
for name, base, current, mapping, margin in [('nonvanishing', B / 'overnight-1201/nonvanishing-closure-retained', B / 'relax-e-1203/nonvanishing-refined-recovery', B / 'sweep-1202/nonvanishing-classification-v9', 536870912), ('grh', B / 'overnight-1201/grh-closure-retained', B / 'reference-1202/grh-final-prune', B / 'sweep-1202/grh-classification-v9', 6300000000)]:
    ident = json.loads((base / 'identity.json').read_text())
    root, _, index, _ = load_retained(base, ident['targets'])
    work = (current / 'result').resolve()
    with gzip.open(mapping / 'classification.json.gz', 'rt') as stream:
        m = json.load(stream)
    ids = set(json.loads((F / (name + '-all-A-proposal-ids.json')).read_text())['command_ids'])
    spans = {(c['module'], c['start'], c['end']): c['id'] for c in m['commands']}
    extra = [e for e in edits_from(m['edits']) if spans[e.module, e.start, e.end] in ids]
    paths = {alias: work / c['path'] for c in m['commands'] for alias in c['aliases']}
    for row in index:
        module = row['module']
        if module not in paths:
            matches = [work / folder / (module.replace('.', '/') + '.lean') for folder in ('', 'src', 'lean')]
            matches = [p for p in matches if p.is_file()]
            assert len(matches) == 1, (module, matches)
            paths[module] = matches[0]
    planner = BatchPlanner(index, work, paths)
    growth = planner.estimate(extra)
    copy, basis = copy_budget(work, clone=True)
    free = shutil.disk_usage(str(__import__('pathlib').Path.home())).free
    required = 26000000000 + margin + growth['prospective_growth_bytes']
    rows[name] = {'at': time.time(), 'free': free, 'commands': len(extra), 'copy_budget': copy, 'copy_basis': basis, 'copy_required': 26000000000 + copy, 'copy_shortfall': max(0, 26000000000 + copy - free + 1), 'whole_batch': growth, 'whole_batch_required': required, 'whole_batch_shortfall': max(0, required - free + 1), 'gate_metadata_reserve': margin}
    (F / 'initial-resource-forecasts.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(name, json.dumps(rows[name]), flush=True)
