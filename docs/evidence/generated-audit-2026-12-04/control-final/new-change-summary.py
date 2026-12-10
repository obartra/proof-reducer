# Release export: machine-specific locations replaced with home/environment expressions.
"""Independent accepted-pass source and generated record accounting."""
from collections import Counter
import gzip, json, sys
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
sys.path.insert(0, str(R))
from stage1.generated_inventory import prepare, check
from stage1.expected_inventory import load_publication
from stage1.sweep import edits_from
from stage1.runtime import sha
G = Path(__file__).parent
name = sys.argv[1]
run = G / name
spec = json.loads((G / (name + '-spec.json')).read_text())
argv = spec['argv']
base = Path(argv[argv.index('--resume-verified') + 1])
prior = Path(argv[argv.index('--accepted-run') + 1])
plan = json.loads((run / 'plan.json').read_text())
old = json.loads((prior / 'plan.json').read_text())
index = [r for r in json.loads((base / 'provenance.json').read_text())['modules'] if r.get('compiled_inventory') != 'unavailable']
edits = edits_from(plan['edits'])
fixed = edits_from(old['edits'])
new = [e for e in edits if e not in fixed]
if old.get('compiled_family_coverage') in {'source-exact-generated-audit-v1', 'expected-generated-v1'}:
    before = load_publication(prior, index, fixed, old)
else:
    gone = {key for e in fixed for key in e.keys}
    whole = {e.module for e in fixed if e.whole}
    before = [{**r, 'declarations': [d for d in r['declarations'] if tuple(d['key']) not in gone]} for r in index if r['module'] not in whole]
after = load_publication(run, index, edits, plan)
mappingpath = Path(plan['expected_generated_inventory']['mapping_path'])
mapping = json.load(gzip.open(mappingpath, 'rt'))
policy = json.loads((run / 'evidence' / plan['expected_generated_inventory']['expected']['path']).read_text())
expected = prepare(before, new, mapping, dependency_artifacts=policy.get('dependency_artifacts'))
receipt = check(before, after, new, expected)
anchors = {tuple(x['key']) for x in expected['source_anchors']}
before_set = {(r['module'], tuple(d['key'])) for r in before for d in r['declarations']}
after_set = {(r['module'], tuple(d['key'])) for r in after for d in r['declarations']}
result = dict(project='nonvanishing', source_commands_accepted=len(new), source_anchor_records_removed=sum((key in anchors for _, key in before_set - after_set)), compiled_records_net_removed=len(before_set) - len(after_set), compiled_records_disappeared=len(before_set - after_set), compiled_records_appeared=len(after_set - before_set), generated_changes_in_new_pass=receipt['change_counts'], generated_families_in_new_pass=receipt['family_counts'], generated_change_events=len(receipt['generated_changes']), generated_distinct_keys=len({tuple(x['key']) for x in receipt['generated_changes']}), retained_source_helper_change_events=sum((tuple(x['source_key']) not in {k for e in new for k in e.keys} for x in receipt['generated_changes'])), source_inventory_rechecked=True, baseline_and_current_reused=True, mapping_sha256=sha(mappingpath), plan_sha256=sha(run / 'plan.json'), delta_receipt=receipt)
path = G / (name + '-new-change-summary.json')
assert not path.exists()
path.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k != 'delta_receipt'}, indent=2))
