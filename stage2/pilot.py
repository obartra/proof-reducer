"""Frozen 100-command pilot with typed fallback and restore only after failures."""
import fcntl,json,pathlib,sys,time
from stage1.runtime import atomic
from stage2.transaction import Transaction,G,load,compiler_failure
from stage2.triage import recovery
from stage2.paths import volume_policy
from stage2.scheduling import remaining_build_budget
project=sys.argv[1];label=sys.argv[2]if len(sys.argv)>2 else'pilot-0001';policy=volume_policy()
if policy:policy.check(G)
lock=(G/'heavy.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
transaction=Transaction(project);plans=load(pathlib.Path(sys.argv[3]))if len(sys.argv)>3 else load(G/project/'fold-plans.json')['plans'][:100]
if not 0<len(plans)<=100:raise ValueError('pilot must be a nonempty subset of its frozen 100-command cohort')
known_bad={p['lemma']for p in plans if p.get('initial_form_failed')};restored=[];recoveries=[]
for f in(G/project).glob('recovery-*.json'):
 previous=load(f);known_bad.update(previous.get('suspects',[]));restored.extend(previous.get('restored',[]))
row=None;trial=None
for number in range(40):
 attempt_label=label if number==0 else label+'-retry-'+str(number)
 atomic(G/project/('pilot-selected-'+attempt_label+'.json'),plans);atomic(G/project/'pilot-selected.json',plans)
 affected=transaction.planner.estimate(transaction.edits(plans))['affected_modules_upper_bound']
 minimum=min(4200,max(120,4.5*affected))
 build_seconds=remaining_build_budget(project,transaction.runner.deadline-time.monotonic(),4200,minimum)
 row,trial=transaction.attempt(plans,attempt_label,build_seconds=build_seconds,build_cap_seconds=4200,repair_folds=True)
 known_bad.update(row.get('compiler_failed_commands',[]));restored.extend(row.get('restored_commands',[]))
 if row['passed']:
  transaction.publish(trial);break
 transaction.clean(trial)
 if not compiler_failure(row):break
 try:change=recovery(project,trial)
 except ValueError as e:
  row['recovery_blocked']=str(e);break
 atomic(trial/'failure-triage.json',change);recoveries.append(str(trial/'failure-triage.json'));known_bad.update(change['suspects']);restored.extend(change['restored']);plans=change['plans']
 if not plans:row['recovery_blocked']='all folds restored';break
 from stage2.scheduling import reserves
 if transaction.runner.deadline-time.monotonic()<sum(reserves(project).values())+120:row['recovery_blocked']='complete final gate/report reserve';break
result=dict(passed=bool(row and row['passed']),cohort=100,commands=len(plans)if row and row['passed']else 0,failed_commands=len(known_bad),failure_rate=len(known_bad)/100,restored=restored,recoveries=recoveries,result=str(trial),reason=row.get('error')if row and not row['passed']else None,rebuilds=sum(h.get('rebuild_count',int(bool(h.get('build_passed'))or h.get('failure_type')=='CommandFailed'))for h in transaction.history),scale_admitted=False)
if result['passed']:
 result.update(actual_tokens=row['before']['leanlean_tokens']-row['after']['leanlean_tokens'],s1_estimate=sum(p['s1_estimate']for p in plans),scale_admitted=len(known_bad)<20 and(row['before']['leanlean_tokens']-row['after']['leanlean_tokens'])>0)
atomic(G/project/'pilot-result.json',result)
from stage2.costs import certify
result=certify(G/project)
print(json.dumps(result),flush=True)
raise SystemExit(0 if result['passed']else 1)
