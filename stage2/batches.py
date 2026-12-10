"""Disk-admitted cumulative folds or identical wrappers, with failed-batch bisection."""
import collections,fcntl,json,pathlib,shutil,sys,time
from stage1.runtime import atomic
from stage2.transaction import Transaction,G,load,compiler_failure
from stage2.wrappers import plan as wrapper_plan
from stage2.scheduling import reserves,module_batches,admission_prefixes,scaling_minimum
from stage2.paths import volume_policy

project,label,mode=sys.argv[1:4]
if mode not in ('fold','wrapper'):raise ValueError('unknown transform')
if mode=='fold'and not label.startswith('scale-'):raise ValueError('fold scaling labels must start scale- for cumulative cost accounting')
policy=volume_policy()
if policy:policy.check(G)
lock=(G/'heavy.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
t=Transaction(project);pilot=load(G/project/'pilot-result.json')
latest=G/project/'latest-result.json'
trial=pathlib.Path(load(latest)['trial'])if latest.exists()else pathlib.Path(pilot['result'])
if load(trial/'status.json').get('published'):
 accepted=load(trial/'source-plan.json')['changes'];t.seed_root=trial/'candidate';t.calibrate(trial)
elif mode=='wrapper':accepted=[];trial=None
else:raise ValueError('requires a published pilot/result')

initial_count=len(accepted)
if mode=='fold'and not pilot['scale_admitted']:raise ValueError('pilot failed scaling criterion')
skipped=collections.Counter();held=[]
if mode=='wrapper':
 proposal=wrapper_plan(project,accepted);pool=proposal['plans'];atomic(G/project/(label+'-proposal.json'),proposal)
 def wrapper_fanout(p):
  found={p['module']}|{r['module']for r in p['references']};todo=list(found)
  while todo:
   for m in t.planner.reverse.get(todo.pop(),set())-found:found.add(m);todo.append(m)
  return len(found)
 for p in pool:p['resource_fanout']=wrapper_fanout(p)
 pool.sort(key=lambda p:(p['resource_fanout'],-p['saved_tokens'],p['name']))
else:
 from stage2.selection import fold_candidates
 pool,skipped,known_restored=fold_candidates(G/project,accepted)
 from stage2.refresh import refresh
 pool=refresh(t,pool,accepted,G/project/(label+'-refresh'))
 pool.sort(key=lambda p:(p['fanout'],p['module'],p['lemma']))
atomic(G/project/(label+'-selection.json'),dict(mode=mode,plans=pool,skipped=dict(skipped),seed=str(trial)))
if mode=='fold':
 minimum=scaling_minimum(project,pool)
 queue,tail=module_batches(pool,minimum=minimum);held.extend(dict(lemma=p['lemma'],reason=f'remaining cohort below {minimum} folds')for p in tail)
else:queue=[pool]
rebuilds=0;number=0;records=[];scaled_build_seconds=0.0;scaled_restored=set(known_restored)if mode=='fold'else set();scaled_attempted=set(scaled_restored);scaled_retries=set();stop_reason='run/rebuild budget'
cost_limit=pilot.get("scale_cost_limit_seconds")
prior_scaled_cost=sum(load(p).get('wall_seconds',0)for p in(G/project).glob('scale-*/evidence/*build-closure.json'))if mode=='fold'else 0
from stage2.costs import scaling_cost
def cost_state(plans,proposed=0):
 return scaling_cost(prior_scaled_cost,scaled_build_seconds,sum(p['kind']=='fold'for p in plans)-pilot['commands'],proposed,cost_limit)if mode=='fold'else None
if mode=="fold" and not cost_limit:raise ValueError("pilot cost certificate required")
# One frozen continuation deadline; every candidate reserves its complete tail.
deadline=finish_deadline=time.time()+t.runner.deadline-time.monotonic()
pilot_trial=pathlib.Path(pilot['result']);seconds_per_module=3.0
if(pilot_trial/'disk-plan.json').exists():
 count=load(pilot_trial/'disk-plan.json')['affected_modules_upper_bound']
 receipts=sorted((pilot_trial/'evidence').glob('*build-closure.json'))
 if count and receipts:seconds_per_module=max(seconds_per_module,1.5*load(receipts[-1])['wall_seconds']/count)
finalization_seconds=sum(reserves(project).values())
while queue and number<80 and time.time()<deadline:
 batch=queue.pop(0)
 if not batch:continue
 if finish_deadline-time.time()<finalization_seconds:
  held.extend(dict(lemma=p['lemma'],reason='mandatory finalization time reserve')for pending in[batch,*queue]for p in pending);queue=[];break
 estimate=t.estimate(accepted+batch,G/project/(label+'-'+str(number+1).zfill(3))/'candidate');need=t.runner.minimum_free+11_000_000_000+estimate['prospective_growth_bytes']+(6_500_000_000 if project=='grh'else 1_500_000_000)
 free=shutil.disk_usage(G).free
 if mode=='fold'and free<=need and len(batch)>minimum:
  # NN prefixes stay >=100; GRH may use its complete smaller remainder.
  for stop in admission_prefixes(batch,minimum=minimum)[1:]:
   prefix=batch[:stop];probe=t.estimate(accepted+prefix,G/project/(label+'-'+str(number+1).zfill(3))/'candidate')
   prefix_need=t.runner.minimum_free+11_000_000_000+probe['prospective_growth_bytes']+1_500_000_000
   if free>prefix_need:
    pending=batch[stop:]+[p for later in queue for p in later]
    queue,tail=module_batches(pending,minimum=minimum)
    held.extend(dict(lemma=p['lemma'],reason=f'remaining cohort below {minimum} folds')for p in tail)
    batch=prefix;estimate=probe;need=prefix_need;break
 affected=t.planner.estimate(t.edits(batch))['affected_modules_upper_bound'];predicted_build=max(120,affected*seconds_per_module);time_needed=finalization_seconds+predicted_build
 if finish_deadline-time.time()<time_needed:
  if mode=='wrapper'and len(batch)>1:
   mid=len(batch)//2;queue[0:0]=[batch[:mid],batch[mid:]];continue
  held.extend(dict(lemma=p['lemma'],reason='whole-batch time admission',required_seconds=time_needed,available_seconds=finish_deadline-time.time())for p in batch);continue
 if free<=need:
  if mode=='wrapper'and len(batch)>1:
   mid=len(batch)//2;queue[0:0]=[batch[:mid],batch[mid:]];continue
  held.extend(dict(lemma=p['lemma'],reason='whole-batch disk admission',required_free=need,actual_free=free,shortfall=need-free)for p in batch);continue
 if mode=='fold':
  available_cost=cost_state(accepted,len(batch))['available']
  if min(7200,available_cost)<predicted_build:
   held.extend(dict(lemma=p['lemma'],reason='rebuild prediction exceeds cost or step budget',cost_limit=cost_limit,predicted_seconds=predicted_build,available_cost_seconds=available_cost)for p in batch);continue
 else:available_cost=7200
 number+=1;name=label+'-'+str(number).zfill(3)
 row,attempt=t.attempt(accepted+batch,name,build_seconds=min(7200,available_cost,max(1,finish_deadline-time.time()-finalization_seconds-10)),repair_folds=mode=='fold',protected=accepted);rebuilds+=row.get('rebuild_count',int(bool(row.get('build_passed'))or row.get('failure_type')=='CommandFailed'))
 scaled_build_seconds+=sum(load(p).get('wall_seconds',0)for p in(attempt/'evidence').glob('*build-closure.json'))
 scaled_attempted.update(p['lemma']for p in batch)
 for repair in(attempt/'rounds').glob('*/failure-triage.json'):scaled_retries.update(load(repair).get('typed_retry',[]))
 record=dict(compiler_restored_commands=row.get('restored_commands',[]),failure_phase=row.get('failure_phase'),trial=str(attempt),new_commands=[p['lemma']for p in batch],passed=row['passed'],error=row.get('error'),predicted_seconds=time_needed,seconds_per_affected_module=seconds_per_module);records.append(record)
 if row['passed']and mode=='fold':
  final_plans=load(attempt/'source-plan.json')['changes'];new_count=sum(p['kind']=='fold'for p in final_plans)-pilot['commands']
  provisional_restored=(scaled_restored|({p['lemma']for p in batch}-{p['lemma']for p in final_plans}))-{p['lemma']for p in final_plans}
  if cost_state(final_plans)['average']>cost_limit or len(provisional_restored)/max(1,len(provisional_restored)+new_count)>=.2:
   record['withheld_by_scaling_guard']=True
   held.extend(dict(lemma=p['lemma'],reason='gate passed but scaling cost/restore guard refused publication',trial=str(attempt))for p in batch)
   t.clean(attempt);break
 if row['passed']:
  try:t.publish(attempt)
  except Exception as error:
   record['publication_error']=repr(error);t.clean(attempt);stop_reason='publication refused: '+repr(error);break
  accepted=load(attempt/'source-plan.json')['changes'];t.seed_root=attempt/'candidate';trial=attempt
  scaled_restored.update(p['lemma']for p in batch if p['lemma']not in {a['lemma']for a in accepted});scaled_restored.difference_update(a['lemma']for a in accepted)
  held.extend(dict(lemma=r['lemma'],reason=r['reason'],trial=str(attempt))for r in row.get('restored_commands',[]))
  atomic(latest,dict(trial=str(attempt),mode=mode,gate=str(attempt/'gate.json')))
  if load(attempt/'setup-write-audit.json')['outside_predicted_affected']:
   held.extend(dict(lemma=p['lemma'],reason='unexpected setup write fan-out; broader resource bound required')for pending in queue for p in pending);queue=[]
  else:t.calibrate(attempt)
 else:
  t.clean(attempt)
  # Kernel, source/inventory, or resource failures are evidence to investigate,
  # not a reason to run blind retries. Only compilation failures are bisected.
  if not compiler_failure(row)and not(mode=='wrapper'and row.get('failure_type')=='WrapperBindingError'):
   stop_reason='stage stopped at '+str(row.get('failure_phase'))+': '+str(row.get('error'))
   held.extend(dict(lemma=p['lemma'],reason=stop_reason,trial=str(attempt))for p in batch);break
  if len(batch)>1:
   mid=len(batch)//2;queue[0:0]=[batch[:mid],batch[mid:]]
  else:
   scaled_restored.add(batch[0]['lemma']);held.append(dict(lemma=batch[0]['lemma'],reason='compiler failure; original declaration restored',trial=str(attempt)))
 resolved_fold_count=len(scaled_restored)+sum(p['kind']=='fold'for p in accepted)-pilot['commands'] if mode=='fold'else 0
 if mode=='fold'and row['passed']and(len(scaled_restored)/max(1,resolved_fold_count)>=.2 or(len(accepted)>initial_count and cost_state(accepted)['average']>cost_limit)):
  held.extend(dict(lemma=p['lemma'],reason='restore-rate or per-fold rebuild-cost guard')for pending in queue for p in pending);queue=[]
 atomic(G/project/(label+'-progress.json'),dict(accepted=len(accepted),attempts=records,held=held,pending=sum(map(len,queue))))
held.extend(dict(lemma=p['lemma'],reason=stop_reason)for batch in queue for p in batch)
result=dict(attempted_commands=len(scaled_attempted),retry_commands=len(scaled_retries&scaled_attempted),retry_rate=len(scaled_retries&scaled_attempted)/max(1,len(scaled_attempted)),restored_commands=sorted(scaled_restored),rebuild_seconds=scaled_build_seconds,average_rebuild_seconds_per_new_accepted=scaled_build_seconds/(len(accepted)-initial_count)if len(accepted)>initial_count else None,cost_limit=cost_limit,restore_rate=len(scaled_restored)/max(1,len(scaled_restored)+sum(p['kind']=='fold'for p in accepted)-pilot['commands'])if mode=='fold'else None,mode=mode,project=project,latest_trial=str(trial)if trial else None,accepted_total=len(accepted),new_accepted=len(accepted)-initial_count,attempts=records,rebuilds=rebuilds,held=held,free_after=shutil.disk_usage(G).free)
if mode=='fold':result.update(prior_scale_compiler_seconds=prior_scaled_cost,cumulative_scale_cost=cost_state(accepted))
atomic(G/project/(label+'-result.json'),result);print(json.dumps(result),flush=True)
