# Release export: machine-specific locations replaced with home/environment expressions.
import json, gzip, sys, time, collections, hashlib
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated')
F = Path(__file__).parent
sys.path.insert(0, str(R))
from stage1.reference_relax import relax
from stage1.sweep import edits_from
from stage1.runtime import sha
project, name = sys.argv[1:3]
run = F / name
plan = json.loads((run / 'plan.json').read_text())
spec = json.loads((F / (name + '-spec.json')).read_text())
a = spec['argv']
refs = Path(a[a.index('--references') + 1])
graph = json.load(gzip.open(refs / 'references.json.gz', 'rt'))
mp = Path(graph['inputs']['original_classification']) / 'classification.json.gz'
assert sha(mp) == graph['inputs']['original_sha256']
m = json.load(gzip.open(mp, 'rt'))
cuts = edits_from(plan['edits'])
new, ids, receipt = relax(graph, m, cuts)
gone = {k for e in cuts for k in e.keys}
live_records = [r for r in m['records'] if not r['already_removed'] and tuple(r['key']) not in gone]
outside = [r for r in live_records if not r['in_cone']]
index = {c['id']: c for c in m['commands']}
fixed = {}
for e in cuts:
    fixed.setdefault(e.module, []).append(e)
absent = {c['id'] for c in m['commands'] if any((e.start <= c['start'] and c['end'] <= e.end for alias in c['aliases'] for e in fixed.get(alias, [])))}
absent.update((r['command_id'] for r in graph['commands'] if r['already_removed']))
examples = {cl: [dict(command_id=r['command_id'], module=r['module'], names=r['names'], lines=r['lines'], leanlean_tokens=r['leanlean_tokens']) for r in new['commands'] if r['command_id'] not in absent and r['classification'] == cl][:10] for cl in 'ABC'}
result = dict(at=time.time(), project=project, run=str(run), source_plan_sha256=sha(run / 'plan.json'), gate_sha256=sha(run / 'gate.json'), reference_sha256=sha(refs / 'references.json.gz'), mapping_sha256=sha(mp), canonical_live_classes=receipt['canonical_live_classes'], new_cohort_classes=receipt['cohort_live_classes'], old_A=receipt['retained_previous_A'], remaining_compiled_records=len(live_records), remaining_cone_records=sum((r['in_cone'] for r in live_records)), remaining_outside_cone_records=len(outside), remaining_buckets=dict(collections.Counter((r['bucket'] for r in outside))), examples=examples)
assert len(live_records) == json.loads((run / 'reference-results.json').read_text())['after']['declarations']
if project == 'nonvanishing':
    old = json.loads((F / 'nonvanishing-lexical-proposal-ids.json').read_text())
    original = old['command_ids']
    allowed = [cid for cid in original if cid not in absent]
    _, selected, lex = relax(graph, m, cuts, allowed_ids=allowed, retry_lexical=True)
    selection = F / ('nonvanishing-lexical-live-' + sha(run / 'plan.json')[:12] + '.json')
    data = dict(schema=1, frozen_reference_sha256=sha(refs / 'references.json.gz'), command_ids=allowed, source=str(F / 'nonvanishing-lexical-proposal-ids.json'), source_sha256=sha(F / 'nonvanishing-lexical-proposal-ids.json'), basis='Original211lexicalcases minus already removed commands; all unselected source commands remain anchors')
    if selection.exists():
        assert json.loads(selection.read_text()) == data
    else:
        selection.write_text(json.dumps(data, indent=2))
    result['lexical_retry'] = dict(requested_original_cases=len(original), already_removed=len(original) - len(allowed), remaining_cases=len(allowed), scoped_classes=lex['cohort_live_classes'], selection=str(selection), selection_sha256=sha(selection))
out = F / (project + '-current-accounting-' + sha(run / 'plan.json')[:12] + '.json')
assert not out.exists()
out.write_text(json.dumps(result, indent=2))
print(json.dumps({k: v for k, v in result.items() if k not in ['examples', 'lexical_retry']}))
print(result.get('lexical_retry', {}))
