# Release export: machine-specific locations replaced with home/environment expressions.
import json, gzip, collections, time, hashlib
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated')
F = Path(__file__).parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
refpath = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/reference-1202/nonvanishing-reference-v9/references.json.gz')
ref = json.load(gzip.open(refpath, 'rt'))
mp = Path(ref['inputs']['original_classification']) / 'classification.json.gz'
mapping = json.load(gzip.open(mp, 'rt'))
assert sha(mp) == ref['inputs']['original_sha256']
rows = {r['command_id']: r for r in ref['commands']}
initial = set(json.loads((F / 'nonvanishing-new-a/generated-relaxation-summary.json').read_text())['proposed_command_ids'])
tested = set(json.loads((F / 'nonvanishing-tested-proposal-ids.json').read_text())['command_ids'])
safe = set(json.loads((F / 'nonvanishing-refined-recovery-plan.json').read_text())['retry_ids'])
prior = json.loads(Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/finish-a-1203/nonvanishing-recovered-a/plan.json').read_text())
current = json.loads((F / 'nonvanishing-refined-recovery/plan.json').read_text())
accepted = set(current['reference_removed_command_ids']) - set(prior['reference_removed_command_ids'])
assert len(initial) == 3226 and len(tested) == 907 and (len(safe) == 285) and (accepted <= safe)
parts = {'accepted': accepted, 'held_inventory_or_source_group': tested - safe, 'withdrawn_from_safe_recovery': safe - accepted, 'unselected_outside_tested_scope': initial - tested}
assert set.union(*parts.values()) == initial and sum(map(len, parts.values())) == len(initial)

def totals(ids):
    return dict(commands=len(ids), lines=sum((rows[c]['lines'] for c in ids)), leanlean_tokens=sum((rows[c]['leanlean_tokens'] for c in ids)), assigned_compiled_records=sum((rows[c]['compiled_records'] for c in ids)))
summary = {k: totals(v) for k, v in parts.items()}
assert totals(accepted) == dict(commands=268, lines=3835, leanlean_tokens=61248, assigned_compiled_records=320)
old = set(json.loads((F / 'nonvanishing-retained-a/generated-relaxation-summary.json').read_text())['proposed_command_ids'])
trial = json.loads((F / 'nonvanishing-retained-a/evidence/trial-0001.json').read_text())
spans = {(r['module'], r['start'], r['end']): c for c, r in rows.items()}
attempted = {spans[e['module'], e['start'], e['end']] for e in trial['edits']}
assert len(old) == 87 and len(attempted) == 22
summary['old_A_selected_resource_stop'] = totals(attempted)
summary['old_A_unselected'] = totals(old - attempted)
report = dict(at=time.time(), reference_sha256=sha(refpath), mapping_sha256=sha(mp), current_source_plan_sha256=sha(F / 'nonvanishing-refined-recovery/plan.json'), span_metric_unit='immutable source-command spans; not cumulative closure metrics', dispositions=summary, command_ids={k: sorted(v) for k, v in parts.items()})
p = F / 'source-dispositions.json'
assert not p.exists()
p.write_text(json.dumps(report, indent=2))
out = R / 'docs/evidence/generated-2026-12-03/nonvanishing/source-dispositions.json'
assert not out.exists()
out.write_bytes(p.read_bytes())
print(json.dumps(summary))
checks = []
guards = {'other:potential_generated_realization', 'other:observed_generated_realization', 'other:unresolved_generated_inventory_group'}
for project, name, priorpath in [('nonvanishing', 'nonvanishing-new-a', Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/finish-a-1203/nonvanishing-recovered-a')), ('grh', 'grh-classify', Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/reference-1202/grh-final-prune'))]:
    spec = json.loads((F / (name + '-spec.json')).read_text())
    a = spec['argv']
    rp = Path(a[a.index('--references') + 1]) / 'references.json.gz'
    g = json.load(gzip.open(rp, 'rt'))
    mp = Path(g['inputs']['original_classification']) / 'classification.json.gz'
    m = json.load(gzip.open(mp, 'rt'))
    assert sha(mp) == g['inputs']['original_sha256']
    pp = json.loads((priorpath / 'plan.json').read_text())
    fixed = {}
    for e in pp['edits']:
        fixed.setdefault(e['module'], []).append(e)
    absent = {c['id'] for c in m['commands'] if any((e['start'] <= c['start'] and c['end'] <= e['end'] for alias in c['aliases'] for e in fixed.get(alias, [])))}
    absent.update((r['command_id'] for r in g['commands'] if r['already_removed']))
    proposed = set(json.loads((F / name / 'generated-relaxation-summary.json').read_text())['proposed_command_ids'])
    live_edges = [e for e in g['references'] if e['producer'] in proposed and e['consumer'] not in absent | proposed]
    assert all((e['kind'] in guards for e in live_edges))
    commands = {c['id']: c for c in m['commands']}
    assert all((commands[c]['bucket'] == 'deletable' and (not commands[c]['cone_keys']) and (not any((m['records'][i]['in_cone'] for i in commands[c]['records']))) for c in proposed))
    checks.append(dict(project=project, proposed_commands=len(proposed), source_reference_violations=0, cone_owner_violations=0, surviving_conditional_edges=dict(collections.Counter((e['kind'] for e in live_edges))), reference_sha256=sha(rp), mapping_sha256=sha(mp), note='Eligibility policy only; no build or kernel acceptance inferred'))
p = F / 'classification-policy-audits.json'
assert not p.exists()
p.write_text(json.dumps(dict(at=time.time(), checks=checks), indent=2))
out = R / 'docs/evidence/generated-2026-12-03/classification-policy-audits.json'
assert not out.exists()
out.write_bytes(p.read_bytes())
print(json.dumps(checks))
