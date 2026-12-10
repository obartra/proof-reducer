"""Read-only inventory failure accounting; no build, pruning or erase."""
import ast,collections,gzip,json,sys
from pathlib import Path
F=Path(__file__).parent
project=sys.argv[1];name=sys.argv[2];number=int(sys.argv[3]) if len(sys.argv)>3 else 1
run=F/name;trial=json.loads((run/f'evidence/trial-{number:04d}.json').read_text());spec=json.loads((F/(name+'-spec.json')).read_text());argv=spec['argv'];get=lambda k:Path(argv[argv.index(k)+1]);base=get('--resume-verified');prior=get('--accepted-run');refdir=get('--references');ref=json.load(gzip.open(refdir/'references.json.gz','rt'));mapping=json.load(gzip.open(Path(ref['inputs']['original_classification'])/'classification.json.gz','rt'));d=ast.literal_eval(trial['reason'].split('candidate compiled inventory differs outside expected generated changes: ',1)[1]);cmds={c['id']:c for c in mapping['commands']};records=collections.defaultdict(list)
for v in mapping['records']:records[tuple(v['key'])].append(v)
roots={}
for key,rs in records.items():
 ids={z['command_id'] for z in rs if z.get('command_id') is not None}
 for cid in ids:
  if any(z['name'] in cmds[cid]['anchors'] for z in rs):roots[key]=cid
selected={(e['module'],e['start'],e['end']) for e in trial['edits']};selected.update((e['module'],e['start'],e['end']) for e in json.loads((prior/'plan.json').read_text())['edits'])
before=json.loads((base/'provenance.json').read_text())['modules'];indices=[]
for p in (run/'evidence').glob('*-index.json'):
 if len(p.name.split('-')[0])<=8:indices.append(p)
# The immutable pre-build manifest and trial time bracket select the native
# parsed output. Runner receipt files have timestamp prefixes and are excluded.
start=trial['started_at'];stop=start+trial['wall_seconds'];matches=[p for p in indices if start<=p.stat().st_mtime<=stop+1];assert len(matches)==1,[(p.name,p.stat().st_mtime) for p in matches];actual=json.loads(matches[0].read_text())
b={(r['module'],tuple(v['key'])):v for r in before for v in r.get('declarations',[])};a={(r['module'],tuple(v['key'])):v for r in actual for v in r.get('declarations',[])};rows=[];changed=collections.Counter()
for module,delta in d.items():
 for kind,keys in delta.items():
  for string in keys:
   key=ast.literal_eval(string);rr=records[key];ids={z['command_id'] for z in rr if z.get('command_id') is not None};prefixes=[(len(k),cid,k) for k,cid in roots.items() if tuple(key[:len(k)])==k]
   if len(ids)!=1 and prefixes:ids={max(prefixes)[1]}
   cid=next(iter(ids)) if len(ids)==1 else None;c=cmds.get(cid);deleted=bool(c and any((alias,c['start'],c['end']) in selected for alias in c['aliases']));status='unmapped' if not c else 'deleted-source-owner' if deleted else 'retained-in-cone-source-owner' if c['cone_keys'] else 'retained-'+c['bucket'];old=b.get((module,key));new=a.get((module,key));occ=lambda v:None if v is None else dict(canonical_module=v.get('canonical_module',module),theorem=v.get('theorem'))
   row=dict(module=module,change=kind,key=list(key),baseline_key_in_cone=any(z['in_cone'] for z in rr),source_status=status,source_command_id=cid,source=None if not c else {k:c[k] for k in ('module','path','start','end','anchors','cone_keys','bucket')},baseline_occurrence=occ(old),actual_occurrence=occ(new));rows.append(row)
   if kind=='changed':
    changed['canonical_owner_changed']+=old.get('canonical_module',module)!=new.get('canonical_module',module);changed['theorem_kind_changed']+=old.get('theorem')!=new.get('theorem')
summary=dict(schema=1,project=project,run=str(run),trial=number,actual_index=str(matches[0]),modules=len(d),events=len(rows),unique_keys=len({tuple(v['key']) for v in rows}),change_counts=dict(collections.Counter(v['change'] for v in rows)),source_status_counts=dict(collections.Counter(v['source_status'] for v in rows)),baseline_cone_key_events=sum(v['baseline_key_in_cone'] for v in rows),changed_field_counts=dict(changed),examples=rows[:10],owner_shift_examples=[v for v in rows if v['change']=='changed'][:10],events_detail=rows,conclusion='Build passed; inventory rejected. No new kernel result. Ownership/occurrence changes are observed; individual source triggering commands are not established by this batch.')
p=F/(name+f'-trial-{number:04d}-inventory-analysis.json');p.write_text(json.dumps(summary,indent=2)+'\n');print({k:v for k,v in summary.items() if k not in ('examples','owner_shift_examples','events_detail')})
