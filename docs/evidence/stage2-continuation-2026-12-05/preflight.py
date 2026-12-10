import pathlib,json,collections,shutil,time,fcntl,sys
from stage2.transaction import Transaction,G,M,load
from stage2.selection import fold_candidates
from stage2.refresh import source_selection
from stage2.scheduling import module_batches,pipeline
from stage2.wrappers import plan as wrapper_plan
from stage1.reference_batches import BatchPlanner
from stage1.runtime import atomic,copy_budget,sha
C=G.parent/'continue-s2-1205'
lock=(G/'heavy.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
def view(project):
 t=Transaction.__new__(Transaction);t.project=project;t.base=G/project;t.data=load(M/project/'input.json');t.ds=load(M/project/'intermediate.json')['commands'];t.original=pathlib.Path(t.data['root']);latest=t.base/'latest-result.json';trial=pathlib.Path(load(latest)['trial'])if latest.exists()else pathlib.Path(load(t.base/'pilot-result.json')['result']);accepted=load(trial/'source-plan.json')['changes']if load(trial/'status.json').get('published')else[];t.seed_root=trial/'candidate'if accepted else t.original;t.seed_changes={p['lemma']:p for p in accepted};t.paths={m['module']:pathlib.Path(m['source'])for m in t.data['modules']};t.sources={str(path.relative_to(t.original)):path.read_bytes()for path in t.paths.values()};t.index=[dict(module=m['module'],imports=m['imports'])for m in t.data['modules']];t.planner=BatchPlanner(t.index,t.seed_root,{m:t.seed_root/p.relative_to(t.original)for m,p in t.paths.items()});t.byname=collections.defaultdict(set);t.setup_bound=None;t.setup_bytes={m:(t.original/'.lake/build/ir'/(m.replace('.','/')+'.setup.json')).stat().st_size for m in t.paths};t.all_setup=sum(t.setup_bytes.values());t.setup_calibration=dict(trial=str(trial),audit_sha256=sha(trial/'setup-write-audit.json'))if accepted else None
 return t,trial,accepted
start=time.time();free=shutil.disk_usage(G).free
if free<=15_100_000_000:raise RuntimeError('read-only preflight free floor')
t,trial,accepted=view('nonvanishing');pool,skipped,restored=fold_candidates(t.base,accepted)
print(json.dumps(dict(phase='frozen-selection',plans=len(pool),skipped=dict(skipped),free=shutil.disk_usage(G).free)),flush=True)
pool,_,fresh_skipped=source_selection(t,pool,accepted,C/'nonvanishing-source-refresh');batches,tail=module_batches(pool)
pilot=load(t.base/'pilot-result.json');prior=sum(load(p).get('wall_seconds',0)for p in t.base.glob('scale-*/evidence/*build-closure.json'));clone,basis=copy_budget(t.seed_root,clone=True);rows=[]
for i,batch in enumerate(batches):
 estimate=t.estimate(accepted+batch,C/('nn-'+str(i))/'candidate');need=max(26_000_000_000+estimate['prospective_growth_bytes']+1_500_000_000,26_000_000_000+clone);current=shutil.disk_usage(G).free
 rows.append(dict(batch=i,commands=len(batch),modules=len({p['module']for p in batch}),min_fanout=min(p['fanout']for p in batch),max_fanout=max(p['fanout']for p in batch),lemma_ids=[p['lemma']for p in batch],predicted_tokens=sum(p['saved_tokens']for p in batch),affected=estimate['affected_modules_upper_bound'],growth=estimate['prospective_growth_bytes'],required_free=need,actual_free=current,shortfall=max(0,need-current),admitted=current>need,build_cost_available=pilot['scale_cost_limit_seconds']*len(batch)-prior,compiled_refresh_required=True))
wrapper=wrapper_plan('nonvanishing',accepted);wr=[]
for p in wrapper['plans']:
 estimate=t.estimate(accepted+[p],C/'wrapper-probe/candidate');need=max(26_000_000_000+estimate['prospective_growth_bytes']+1_500_000_000,26_000_000_000+clone);current=shutil.disk_usage(G).free;wr.append(dict(lemma=p['lemma'],name=p['name'],predicted_tokens=p['saved_tokens'],required_free=need,actual_free=current,shortfall=max(0,need-current),admitted=current>need))
row=dict(started=start,finished=time.time(),free_before=free,free_after=shutil.disk_usage(G).free,seed=str(trial),source_candidates=len(pool),fresh_skips=fresh_skipped,known_restored=sorted(restored),tail=len(tail),batches=rows,wrappers=wr,clone_required_free=26_000_000_000+clone,pilot_median=pilot['cost']['median_seconds'],scale_cost_limit=pilot['scale_cost_limit_seconds'],prior_scale_compiler_seconds=prior,policy='read-only source/current .ilean and artifact-size planning; native metadata refresh and full independent gate mandatory before acceptance')
atomic(C/'admission-preflight.json',row);print(json.dumps({k:v for k,v in row.items()if k not in ('batches','wrappers','fresh_skips')}),flush=True);print(json.dumps(dict(batches=[{k:v for k,v in r.items()if k!='lemma_ids'}for r in rows],wrappers_min=min(wr,key=lambda r:r['required_free']))),flush=True)
