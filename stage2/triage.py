"""Locate failed inline blocks and prepare typed-have retries or bounded restores."""
import collections,json,pathlib,re
from stage2.folding import beta_fold,Skip
from stage2.scheduling import edit_intervals
from stage2.transaction import G,M,load

def recovery(project,trial,logs=None):
 p=G/project;ds=load(M/project/'intermediate.json')['commands'];old=load(trial/'source-plan.json')['changes'];props={x['id']:x for x in load(p/'proposals.json')['proposals']};meta={}
 for f in[*(p/'calls').glob('*.jsonl'),*(p/'calls-expanded').glob('*.jsonl')]:
  for line in f.open():
   x=json.loads(line)
   if 'name'in x:meta[x['name']]=x
 patches=edit_intervals(old)
 def shifted(path,offset):return offset+sum(n-(b-a)for a,b,n in patches[path]if b<=offset)
 errors=[];suspects=set()
 for log in(logs if logs is not None else(trial/'evidence').glob('*build-closure.log')):
  for match in re.finditer(r'^error: (.+?\.lean):(\d+):(\d+): (.*)$',log.read_text(),re.M):
   path,line,col,message=match.groups();path=path.removeprefix(str(trial/'candidate')+'/');line=int(line);col=int(col);source=(trial/'candidate'/path).read_bytes();lines=source.splitlines(keepends=True);offset=sum(len(x)for x in lines[:line-1])+len(lines[line-1].decode()[:col].encode());exact=[];callers=[]
   for x in old:
    if x['kind']!='fold'or x['path']!=path:continue
    start=shifted(path,x['use_start']);end=start+len(x['replacement'].encode())
    if start<=offset<=end:exact.append(x['lemma'])
    user=ds[x['user']]
    if shifted(path,user['start'])<=offset<=shifted(path,user['end']):callers.append(x['lemma'])
   chosen=exact or callers
   if not chosen:chosen=[x['lemma']for x in old if x['kind']=='fold'and x['path']==path]
   suspects.update(chosen);errors.append(dict(path=path,line=line,column=col,message=message,folds=chosen,exact_inline=bool(exact)))
 if not suspects:raise ValueError('failure has no attributable compiler source error; no blind retry')
 plans=[];restored=[];changed=[]
 for oldplan in old:
  if oldplan['lemma']not in suspects:plans.append(oldplan);continue
  if oldplan['form']=='instantiated have':
   restored.append(dict(lemma=oldplan['lemma'],name=oldplan['name'],reason='typed-have proof failed under caller context',errors=errors));continue
  x=props[oldplan['lemma']];a,u=ds[x['id']],ds[x['user']]
  try:
   new=beta_fold(a,u,x['use'],meta[a['name']],meta[u['name']],typed=True);new.update(fanout=oldplan['fanout'],s1_estimate=oldplan['s1_estimate'],initial_form_failed=True,failure_cause='direct proof needs original instantiated proposition or original tactic context')
   plans.append(new);changed.append(new['lemma'])
  except Skip as e:restored.append(dict(lemma=oldplan['lemma'],name=oldplan['name'],reason=str(e),errors=errors))
 return dict(plans=plans,typed_retry=changed,restored=restored,suspects=sorted(suspects),errors=errors)
