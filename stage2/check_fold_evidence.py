"""Independently check exported record hashes, publication gates and source savings."""
import gzip,hashlib,json,pathlib,shutil
from stage1.leanlean_tokens import count_lean_tokens_in_source
from stage1.adapter import AXIOMS
from stage2.transaction import R,G,load
OUT=R/'docs/evidence/stage2-folding-2026-12-05'
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check():
 if shutil.disk_usage(G).free<=27_000_000_000:raise RuntimeError('evidence-check receipt admission')
 manifest=load(OUT/'raw-bindings.json')
 for row in manifest:
  path=OUT/row['export'];assert sha(path)==row['export_sha256'],path
  if row.get('export_encoding')=='gzip':
   with gzip.open(path,'rb')as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['raw_sha256'],path
  else:assert sha(path)==row['raw_sha256'],path
 runtimes=0
 for path in G.glob('*launch.json'):
  launch=load(path)
  if 'source_binding_sha256'not in launch:continue
  runtime=pathlib.Path(launch['cwd']);binding=runtime/'source-binding.json';assert sha(binding)==launch['source_binding_sha256']
  for row in load(binding)['files']:assert sha(runtime/row['path'])==row['sha256'],(runtime,row['path'])
  runtimes+=1
 checked=[]
 for project,rows in load(OUT/'trials.json').items():
  for row in rows:
   status=row['status']
   if not status.get('published'):continue
   trial=pathlib.Path(row['trial']);plan=load(trial/'source-plan.json');gate=load(trial/'gate.json')
   assert status['passed']and gate['passed']and gate['tier']=='kernel'and gate['exact_statement_diff']=='pass'
   assert all(set(r['axioms'])<=AXIOMS for r in gate['statements'].values())
   assert all(r['replay']['exit_code']==0 for r in gate['kernel_replay'])
   assert len(plan['changes'])==status['source_commands_removed']
   assert sum(p['saved_tokens']for p in plan['changes'])==status['before']['leanlean_tokens']-status['after']['leanlean_tokens']
   for path,expected in plan['after'].items():assert sha(trial/'candidate'/path)==expected,(trial,path)
   contexts=trial/'contexts.json'
   if project=='nonvanishing'and trial.name=='pilot-0009':
    strict=trial/'strict-context-audit';assert load(strict/'result.json')['passed'];certificate=load(strict/'certification.json');assert certificate['original_publication_sha256']==sha(trial/'publication.json');assert certificate['strict_result_sha256']==sha(strict/'result.json')
   assert load(contexts)['passed'];assert load(trial/'inventory-check.json')['passed']
   checked.append(dict(project=project,trial=str(trial),commands=len(plan['changes']),net_tokens=status['before']['leanlean_tokens']-status['after']['leanlean_tokens']))
 result=dict(passed=True,exported_records=len(manifest),frozen_runtimes_checked=runtimes,published_results=checked)
 (OUT/'evidence-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':check()
