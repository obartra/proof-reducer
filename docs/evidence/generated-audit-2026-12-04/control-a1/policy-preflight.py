# Release export: machine-specific locations replaced with home/environment expressions.
import gzip, json, sys, time
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
sys.path.insert(0, str(R))
from stage1.generated_inventory import prepare, check
from stage1.sweep import edits_from
from stage1.runtime import sha
G = Path(__file__).parent
F = G.parent / 'expected-f-1204'
base = G.parent / 'overnight-1201/nonvanishing-closure-retained'
mappingpath = G.parent / 'sweep-1202/nonvanishing-classification-v9/classification.json.gz'
mapping = json.load(gzip.open(mappingpath, 'rt'))
index = [r for r in json.loads((base / 'provenance.json').read_text())['modules'] if r.get('compiled_inventory') != 'unavailable']
rows = []
for name in ['nonvanishing-expected-A-resume1', 'nonvanishing-expected-A-recovery2']:
    run = F / name
    trial = json.loads((run / 'evidence/trial-0001.json').read_text())
    plan = json.loads((run / 'plan.json').read_text())
    selected = edits_from(plan['edits']) + edits_from(trial['edits'])
    actualpath = run / 'evidence/000002-index.json'
    actual = json.loads(actualpath.read_text())
    expected = prepare(index, selected, mapping)
    receipt = check(index, actual, selected, expected)
    rows.append(dict(run=str(run), source_commands_in_trial=len(trial['edits']), actual_sha256=sha(actualpath), pre_build_source_map_sha256=sha(mappingpath), inventory_policy=receipt['rule'], passed=True, generated_change_counts=receipt['change_counts'], generated_family_counts=receipt['family_counts'], records_after=receipt['records_after'], new_kernel_gate=False, published=False))
result = dict(at=time.time(), read_only=True, no_build=True, old_failed_candidates_remain_unpublished=True, policy_replays=rows)
(G / 'policy-preflight.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
