"""Identical-statement wrapper deletion with explicit reference-binding checks."""
import collections,gzip,json,pathlib,re
from stage1.leanlean_tokens import count_lean_tokens_in_source
from stage1.references import NAME
from stage1.references import tokens
from stage2.folding import Skip,render
from stage2.vendor.alpha import equivalent
from stage2.paths import M,G,load
def logical(name):
 parts=name.split('.')
 if parts[0]=='_private':
  number=next((i for i,p in enumerate(parts)if p.isdecimal()),None)
  if number is not None:return '.'.join(parts[number+1:])
 return name

def expand_dot(raw,start,end,replacement):
 """Desugar only anonymous dots or a balanced parenthesized receiver."""
 if raw[max(0,start-1):start]!=b'.':return start,end,replacement
 dot=start-1
 if dot==0 or raw[dot-1:dot].isspace()or raw[dot-1:dot]in(b'(',b'[',b':',b'=',b','):
  return dot,end,replacement
 ts=tokens(raw[:dot])
 if not ts or ts[-1][0]!=')'or ts[-1][2]!=dot:raise Skip('unsupported dot-notation receiver')
 depth=0
 for token,a,b in reversed(ts):
  if token==')':depth+=1
  elif token=='(':
   depth-=1
   if depth==0:return a,end,'('+replacement+' '+raw[a:dot].decode()+')'
 raise Skip('unbalanced dot-notation receiver')

def plan(project,folds=()):
 data=load(M/project/'input.json');analysis=load(M/project/'intermediate.json');ds=analysis['commands'];root=pathlib.Path(data['root']);byname={d['name']:d for d in ds};targets=set(json.loads((pathlib.Path(data['run'])/'identity.json').read_text())['targets']);sources={m['module']:pathlib.Path(m['source']).read_bytes()for m in data['modules']};paths={m['module']:str(pathlib.Path(m['source']).relative_to(root))for m in data['modules']};refs=collections.defaultdict(list)
 for r in data['references']:refs[r['target']].append(r)
 with gzip.open(M/project/'final/wrappers.json.gz','rt')as f:wrappers=json.load(f)
 metadata_path=G/project/'wrapper-interfaces.json';interfaces=json.loads(metadata_path.read_text())if metadata_path.exists()else{}
 oldpatches=collections.defaultdict(list);folded={p['name']for p in folds}
 for p in folds:
  oldpatches[p['path']].append((p['deletion_start'],p['deletion_end']))
  if p['kind']=='fold':oldpatches[p['path']].append((p['use_start'],p['use_end']))
  else:
   for ref in p['references']:oldpatches[ref['path']].append((ref['start'],ref['end']))
 def overlaps(path,a,b):return any(a<y and x<b for x,y in oldpatches[path])
 proposed=[];skips=collections.Counter();details=[];selected=set()
 for w in sorted(wrappers,key=lambda w:(w['source_use_count'],w['name'])):
  a=ds[w['id']];target=w['target'];outrefs=[]
  try:
   if w['statement_equality']!='identical':raise Skip('statement is not known identical')
   left,right=interfaces.get(a['name']),interfaces.get(target)
   if left is None or right is None or 'raw'not in left or 'raw'not in right:raise Skip('independent raw wrapper type evidence unavailable')
   if not equivalent(left['raw'],right['raw']):raise Skip('normalized match is not raw alpha-equal')
   if a['name']in targets:raise Skip('target theorem')
   if a['name']in folded:raise Skip('already folded')
   if target in folded:raise Skip('wrapped callee was folded away')
   if a['decorated']or a['compound']:raise Skip('retained attribute/instance/compound')
   if not a.get('theorem')and(not w['identity_eta']or re.search(r'\.\s*\{',a.get('body',''))):raise Skip('definition is not a universe-safe identity eta alias')
   if not a.get('theorem'):
    left,right=interfaces.get(a['name']),interfaces.get(target)
    if left is None or right is None:raise Skip('definition alias interface metadata unavailable')
    if left['universe_params']or right['universe_params']:raise Skip('polymorphic definition alias requires universe instantiation rewrite')
    if left['binders']!=right['binders']:raise Skip('definition alias binder names differ; named-argument rewrite needed')
   if a['compiled_unmapped_users']:raise Skip('unmapped compiled user')
   if overlaps(a['path'],a['start'],a['end']):raise Skip('source command contains an accepted fold')
   if target in selected:raise Skip('callee selected for deletion')
   if any(x['target']==a['name']for x in proposed):raise Skip('would delete another selected wrapper callee')
   for ref in refs[a['name']]:
    m=ref['module'];raw=sources[m];path=paths[m];start,end=ref['start'],ref['end']
    if m==a['module']and a['start']<=start<a['end']:continue
    if overlaps(path,start,end):raise Skip('reference moved into an accepted fold; fresh inventory needed')
    owner=ref['owner'];user=byname.get(owner)
    while user is None and owner and'.'in owner:owner=owner.rsplit('.',1)[0];user=byname.get(owner)
    if user is None or user['module']!=m or not user['start']<=start<user['end']:raise Skip('attribute/syntax/unmapped source reference')
    if user['name']in targets and(start<user['start']+(user.get('body_offset')or 10**12)):raise Skip('target statement reference')
    spelling=raw[start:end].decode()
    # `.ilean` includes the leading dot for anonymous constructor syntax, but
    # excludes it for a receiver projection. Normalize both before desugaring.
    if spelling.startswith('.')and a['name'].endswith(spelling):start+=1;spelling=spelling[1:]
    if not(a['name']==spelling or a['name'].endswith('.'+spelling))or raw[end:end+2]==b'.{':raise Skip('explicit universe/non-identifier reference')
    choices=[]
    if not target.startswith('_private.'):choices.append('_root_.'+target)
    callee=byname.get(target)
    if target.startswith('_private.'):
     short=target.rsplit('.',1)[-1]
     if short in {v for v,a,b in tokens(raw[user['start']:start])}:raise Skip('private callee spelling may be locally shadowed')
     if logical(user['name']).rsplit('.',1)[0]==logical(target).rsplit('.',1)[0]and callee and callee['module']==m:choices.append(short)
     for seen in refs[target]:
      if seen['module']==m and user['start']<=seen['start']<user['end']:
       text=raw[seen['start']:seen['end']].decode()
       if NAME.fullmatch(text):choices.append(text)
    if not choices:raise Skip('private callee inaccessible to a source user')
    replacement=min(choices,key=lambda text:(count_lean_tokens_in_source(text),len(text)))
    callee_spelling=replacement
    start,end,replacement=expand_dot(raw,start,end,replacement)
    if overlaps(path,start,end):raise Skip('expanded dot receiver overlaps accepted fold')
    callee_start=replacement.encode().index(callee_spelling.encode())
    outrefs.append(dict(module=m,path=path,start=start,end=end,replacement=replacement,user_name=user['name'],expected_callee=target,callee_start=callee_start,callee_end=callee_start+len(callee_spelling.encode())))
   outrefs=list({(r['path'],r['start'],r['end']):r for r in outrefs}.values())
   additions=[(a['path'],a['start'],a['end'])]+[(r['path'],r['start'],r['end'])for r in outrefs]
   previous=[(p['path'],p['deletion_start'],p['deletion_end'])for p in proposed]+[(r['path'],r['start'],r['end'])for p in proposed for r in p['references']]
   if any(path==oldpath and start<oldend and oldstart<end for path,start,end in additions for oldpath,oldstart,oldend in previous):raise Skip('overlapping wrapper source plan')
   delta=a['command_tokens']+sum(count_lean_tokens_in_source(sources[r['module']][r['start']:r['end']].decode())-count_lean_tokens_in_source(r['replacement'])for r in outrefs)
   if delta<=0:raise Skip('nonpositive exact rendered wrapper saving')
   row=dict(computational=not a.get('theorem'),alias_binding=dict(name=a['name'],target=target,olean=interfaces[a['name']]['olean'],target_olean=interfaces[target]['olean'])if not a.get('theorem')else None,kind='wrapper',lemma=a['id'],name=a['name'],target=target,module=a['module'],path=a['path'],deletion_start=a['start'],deletion_end=a['end'],references=outrefs,saved_tokens=delta,s1_estimate=w['command_token_upper_bound'],before_tokens=a['command_tokens'],after_reference_delta_tokens=delta-a['command_tokens'])
   proposed.append(row);selected.add(a['name'])
  except Skip as e:skips[str(e)]+=1;details.append(dict(name=a['name'],reason=str(e)))
 return dict(plans=proposed,skips=dict(skips),details=details,inputs=dict(project=project,source_wrappers=len(wrappers)))
