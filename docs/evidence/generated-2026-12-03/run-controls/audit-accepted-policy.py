# Release export: machine-specific locations replaced with home/environment expressions.
import json, gzip, collections, hashlib, time
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated')
F = Path(__file__).parent
run = F / 'nonvanishing-refined-recovery'
prior = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/finish-a-1203/nonvanishing-recovered-a')
refpath = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/reference-1202/nonvanishing-reference-v9/references.json.gz')
ref = json.load(gzip.open(refpath, 'rt'))
mapping_path = Path(ref['inputs']['original_classification']) / 'classification.json.gz'
mapping = json.load(gzip.open(mapping_path, 'rt'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(mapping_path) == ref['inputs']['original_sha256']
plan = json.loads((run / 'plan.json').read_text())
old = json.loads((prior / 'plan.json').read_text())
accepted = set(plan['reference_removed_command_ids']) - set(old['reference_removed_command_ids'])
assert len(accepted) == 268
fixed = {}
for e in plan['edits']:
    fixed.setdefault(e['module'], []).append(e)
absent = {c['id'] for c in mapping['commands'] if any((e['start'] <= c['start'] and c['end'] <= e['end'] for alias in c['aliases'] for e in fixed.get(alias, [])))}
absent.update((r['command_id'] for r in ref['commands'] if r['already_removed']))
assert accepted <= absent
ignored = {'other:potential_generated_realization', 'other:observed_generated_realization', 'other:unresolved_generated_inventory_group'}
surviving = [e for e in ref['references'] if e['producer'] in accepted and e['consumer'] not in absent]
forbidden = [e for e in surviving if e['kind'] not in ignored]
assert not forbidden
commands = {c['id']: c for c in mapping['commands']}
assert all((commands[c]['bucket'] == 'deletable' and (not commands[c]['cone_keys']) and (not any((mapping['records'][i]['in_cone'] for i in commands[c]['records']))) for c in accepted))
report = dict(at=time.time(), source_plan_sha256=sha(run / 'plan.json'), gate_sha256=sha(run / 'gate.json'), reference_sha256=sha(refpath), mapping_sha256=sha(mapping_path), accepted_commands=268, surviving_nonexempt_source_edges=0, ignored_conditional_edges=dict(collections.Counter((e['kind'] for e in surviving))), accepted_source_kinds=dict(collections.Counter((commands[c]['kind'] for c in accepted))), cone_owned_accepted_commands=0, kept_instances_syntax_attributes_unmapped=True, method='Independent edge scan over exact source-plan absences; does not call fixed_point or relax; full gate and source reconstruction validated separately')
p = F / 'accepted-source-policy-audit.json'
assert not p.exists()
p.write_text(json.dumps(report, indent=2))
out = R / 'docs/evidence/generated-2026-12-03/nonvanishing/nonvanishing-refined-recovery/accepted-source-policy-audit.json'
assert not out.exists()
out.write_bytes(p.read_bytes())
print(json.dumps(report))
