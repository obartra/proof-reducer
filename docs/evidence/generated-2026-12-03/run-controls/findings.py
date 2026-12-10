"""Read-only trial/inventory mechanism audit. No source/artifact mutation."""
from collections import defaultdict,Counter
import gzip,hashlib,json,sys
from pathlib import Path
F=Path(__file__).parent
name=sys.argv[1];run=F/name
spec=json.loads((F/(name+'-spec.json')).read_text());a=spec['argv'];refs=Path(a[a.index('--references')+1]);ref=json.load(gzip.open(refs/'references.json.gz','rt'));mapping_path=Path(ref['inputs']['original_classification'])/'classification.json.gz';mapping=json.load(gzip.open(mapping_path,'rt'));commands={c['id']:c for c in mapping['commands']};spans={(alias,c['start'],c['end']):c['id'] for c in commands.values() for alias in c['aliases']};records=defaultdict(list)
for r in mapping['records']:records[tuple(r['key'])].append(r)
relax=json.load(gzip.open(run/'generated-relaxation.json.gz','rt'));guard_by_key=defaultdict(list)
for item in relax['dropped_edges']:
 e=item['edge'];ev=e.get('evidence',{})
 if not isinstance(ev,dict):continue
 for h in ev.get('retained_helpers',[]):guard_by_key[tuple(h['key'])].append(dict(producer=e['producer'],consumer=e['consumer'],module=e['module'],line=e.get('line'),kind=e['kind'],frozen_edge_index=item['frozen_edge_index'],base_name=ev.get('base_name'),helper=h))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
trials=[]
for p in sorted((run/'evidence').glob('trial-*.json')):
 t=json.loads(p.read_text());ids={spans[e['module'],e['start'],e['end']] for e in t['edits']};row=dict(trial=t['number'],passed=t['passed'],commands=t['commands'],plan_sha256=sha(p),source_command_ids=sorted(ids),wall_seconds=t['wall_seconds'],reason=t.get('reason'),build_passed=t.get('build_passed',False),inventory_passed=t.get('inventory_passed',False),full_gate=t.get('full_gate',False))
 if t.get('inventory_difference'):
  diff=Path(t['inventory_difference']);d=json.loads(diff.read_text());missing_keys={tuple(key) for m in d.values() for key,owner in m['missing']};extra_keys={tuple(key) for m in d.values() for key,owner in m['extra']};changes=[]
  for module,delta in sorted(d.items()):
   for side in ['missing','extra']:
    for key,owner in delta[side]:
     rs=records[tuple(key)];cone=any(r['in_cone'] for r in rs);links=[g for g in guard_by_key[tuple(key)] if g['producer'] in ids]
     owners=sorted({r['command_id'] for r in rs if r.get('command_id') is not None})
     changes.append(dict(module=module,change=side,key=key,canonical_module=owner,names=sorted({r['name'] for r in rs}),known_to_baseline=bool(rs),in_frozen_cone=cone,source_owners=[dict(command_id=c,names=commands[c]['anchors'],module=commands[c]['module'],deleted=c in ids) for c in owners],matching_removed_possible_realizers=[dict(**g,names=commands[g['producer']]['anchors']) for g in links],mechanism=('per-module occurrence/canonical ownership relocation' if tuple(key) in missing_keys&extra_keys else 'record disappeared from module inventory' if side=='missing' else 'record appeared or changed canonical ownership'),cone_explanation=('key already in frozen cone; graph omitted a source-to-realization/ownership condition' if cone else 'outside-cone generated inventory changed; no target-proof necessity established'),individual_cause_proved=False))
  row.update(finding='unchanged compiled inventory rejected deletion batch',inventory_diff_sha256=sha(diff),changed_modules=len(d),changes=changes)
 elif t.get('failure_receipt'):
  r=t['failure_receipt'];row.update(finding='source build or gate subprocess failed' if r.get('exit_code',0)>=0 else 'resource/signal stop; no logical necessity claim',failure_excerpt=t.get('failure_excerpt'),failure_receipt=r)
 trials.append(row)
result=dict(schema=1,run=str(run),source_commit=json.loads((F/(name+'-job.json')).read_text())['source_commit'],frozen_reference_sha256=sha(refs/'references.json.gz'),mapping_sha256=sha(mapping_path),relaxation_sha256=sha(run/'generated-relaxation.json.gz'),trials=trials,trial_counts=dict(Counter('passed' if t['passed'] else t.get('finding','resource/admission/time stop') for t in trials)),note='Exact generated keys/module changes are observed. Matching removed realizers are candidate source links, not individual causation proofs. No gate checks are relaxed; failed cuts require restoration and final combined full gate.')
with gzip.open(F/(name+'-soundness-findings.json.gz'),'wt') as f:json.dump(result,f,sort_keys=True)
print(json.dumps(dict(name=name,trials=len(trials),counts=result['trial_counts'],changes=sum(len(t.get('changes',[])) for t in trials))))
