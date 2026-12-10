"""Export compact source-transform records; leave compiled/build payload local."""
import collections,gzip,hashlib,json,pathlib,shutil,time
from stage1.runtime import atomic
from stage2.transaction import G,R,load
OUT=R/'docs/evidence/stage2-folding-2026-12-05'

def digest(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def export():
 if shutil.disk_usage(G).free<=28_000_000_000:raise RuntimeError('evidence export admission: 1 GB budget plus 27 GB stop reserve')
 OUT.mkdir(parents=True,exist_ok=True);manifest=[];resources=[];cleanups=[];summaries={};exported_bytes=0;export_minimum_free=shutil.disk_usage(G).free
 if(OUT/'resources.json').exists():export_minimum_free=min(export_minimum_free,load(OUT/'resources.json')['minimum_free'])
 def save(path,label=None):
  nonlocal exported_bytes,export_minimum_free
  if not path.exists():return
  free=shutil.disk_usage(G).free;export_minimum_free=min(free,export_minimum_free)
  if free<=27_000_000_000 or exported_bytes+path.stat().st_size>1_000_000_000:raise RuntimeError('evidence export disk budget')
  exported_bytes+=path.stat().st_size
  relative=path.relative_to(G);dest=OUT/(label or str(relative))
  dest.parent.mkdir(parents=True,exist_ok=True)
  encoding='identity'
  if path.stat().st_size>100_000 and path.suffix!='.gz':
   encoding='gzip'
   dest=pathlib.Path(str(dest)+'.gz')
   with path.open('rb')as source,gzip.open(dest,'wb')as out:shutil.copyfileobj(source,out)
  else:shutil.copy2(path,dest)
  manifest.append(dict(raw_path=str(path),raw_sha256=digest(path),raw_bytes=path.stat().st_size,export=str(dest.relative_to(OUT)),export_sha256=digest(dest),export_encoding=encoding))
 for project in('nonvanishing','grh'):
  base=G/project;trials=[]
  for trial in sorted(base.iterdir()):
   if not trial.is_dir()or not(trial/'status.json').exists():continue
   status=load(trial/'status.json');trials.append(dict(trial=str(trial),status=status));resources.append(dict(path=str(trial/'status.json'),minimum_free=status.get('minimum_free_bytes'),peak_rss=status.get('peak_rss_bytes'),wall_seconds=status.get('wall_seconds')))
   for name in('status.json','publication.json','gate.json','inventory-check.json','contexts.json','wrapper-bindings.json','disk-plan.json','cleaned.json','source-scratch-cleaned.json','setup-write-audit.json','setup-calibration.json','source-plan.json'):
    save(trial/name)
   for name in('cleaned.json','source-scratch-cleaned.json'):
    if(trial/name).exists():cleanups.append(dict(load(trial/name),trial=str(trial),kind=name))
   rounds=[]
   for folder in sorted((trial/'rounds').glob('*'),key=lambda p:int(p.name)):
    if(folder/'failure-triage.json').exists():
     row=load(folder/'failure-triage.json');row.pop('plans',None);rounds.append(dict(round=int(folder.name),**row))
   if rounds:atomic(OUT/project/trial.name/'compiler-repairs.json',rounds)
   for path in(trial/'rounds').glob('*/remaining-write-budget.json'):save(path)
   for receipt in(trial/'evidence').glob('*.json'):
    row=load(receipt)
    if 'wall_seconds'in row:resources.append(dict(path=str(receipt),minimum_free=row.get('minimum_free_bytes',row.get('minimum_free')),peak_rss=row.get('peak_rss_bytes',row.get('peak_rss')),wall_seconds=row['wall_seconds']))
    save(receipt)
   for folder in('strict-context-audit',):
    for path in(trial/folder).rglob('*.json'):save(path)
    for path in(trial/folder).rglob('*.jsonl'):save(path)
  summaries[project]=trials
  for path in base.glob('*result.json'):save(path)
  for path in base.glob('*selection.json'):save(path)
  for path in base.glob('*proposal.json'):save(path)
  for path in base.glob('*preflight.json'):save(path)
  for name in('gate-input-binding.json','wrapper-interfaces.json','fold-plans.json','pilot-resume-admission.json','pilot-cost-certification.json','pilot-cost-certification-v1.json','unchanged-result-audit.json'):save(base/name)
 for folder in('strict-context-controls','alias-context-controls','native-controls'):
  for path in(G/folder).rglob('*.json'):save(path)
  for path in(G/folder).rglob('*.jsonl'):save(path)
  for path in(G/folder).rglob('*.lean'):save(path)
  for path in(G/folder).rglob('*.py'):save(path)
 for name in('s2-pure-checks.log','s2-pure-checks-final.log','native-final-434.log','native-final-435.log','folding-kernel-fixtures.log','strict-context-controls.log','alias-context-controls.log','grh-legacy-gate-guard.json','cost-allocation-v1.py','failed-source-scratch-erase-manifest.json.gz','failed-source-scratch-cleanup.json','clean-failed-source-scratch.py','failed-controller-bytecode-erase-manifest.json','failed-controller-bytecode-cleanup.json','clean-failed-controller-bytecode.py'):save(G/name)
 for path in G.glob('runtime-*/source-binding.json'):save(path)
 for path in G.glob('*launch.json'):save(path)
 for path in G.glob('*scheduling-stop.json'):save(path)
 for path in G.glob('*job.json'):
  save(path);row=load(path);resources.append(dict(path=str(path),minimum_free=row.get('minimum_free'),peak_rss=row.get('peak_rss'),wall_seconds=row.get('wall_seconds')))
 for path in G.glob('*receipt.json'):
  save(path);row=load(path);resources.append(dict(path=str(path),minimum_free=row.get('minimum_free'),peak_rss=row.get('peak_rss'),wall_seconds=row.get('wall_seconds')))
 atomic(OUT/'raw-bindings.json',manifest);atomic(OUT/'trials.json',summaries);atomic(OUT/'cleanup-ledger.json',cleanups);atomic(OUT/'resource-ledger.json',resources)
 free_after=shutil.disk_usage(G).free
 atomic(OUT/'resources.json',dict(at=time.time(),minimum_free=min(export_minimum_free,free_after,min(r['minimum_free']for r in resources if r.get('minimum_free'))),peak_rss=max(r['peak_rss']for r in resources if r.get('peak_rss')),free_after=free_after,paid_api_runs=0,hosted_ci_runs=0))
 print('exported',len(manifest),'records',flush=True)
if __name__=='__main__':export()
