"""Receipt-derived amortized compiler cost; shared rebuilds are allocated explicitly."""
import collections,json,pathlib,statistics,re,hashlib
from stage1.runtime import atomic
from stage2.paths import load

def scaling_cost(prior_seconds,current_seconds,accepted,proposed,limit):
 spent=prior_seconds+current_seconds
 return dict(spent=spent,available=limit*(accepted+proposed)-spent,average=spent/accepted if accepted else None)
def ledger(base,accepted,imports=None):
 costs=collections.defaultdict(float);receipts=[];reverse=collections.defaultdict(set)
 for module,deps in(imports or{}).items():
  for dep in deps:reverse[dep].add(module)
 footprints={}
 def footprint(module):
  if module not in footprints:
   found={module};todo=[module]
   while todo:
    for child in reverse[todo.pop()]-found:found.add(child);todo.append(child)
   footprints[module]=found
  return footprints[module]
 for trial in sorted(base.glob('pilot-*')):
  if not trial.is_dir():continue
  for number,receipt in enumerate(sorted((trial/'evidence').glob('*build-closure.json'))):
   row=load(receipt);seconds=row.get('wall_seconds',0)
   source=trial/'rounds'/str(number)/'source-plan.json'
   if not source.exists():source=trial/'source-plan.json'
   if not source.exists():continue
   plans={p['lemma']:p for p in load(source)['changes']};active=set(plans)&accepted;charged=active or accepted
   log=pathlib.Path(row.get('log',str(receipt.with_suffix('.log'))))
   if not log.is_absolute():log=receipt.parent/log
   jobs=[];weights=collections.defaultdict(float)
   authenticated=log.exists()and(not row.get('log_sha256')or hashlib.sha256(log.read_bytes()).hexdigest()==row['log_sha256'])
   if authenticated:
    for module,duration,unit in re.findall(r'\b(?:Built|Building) ([A-Za-z0-9_\.\:]+) \(([0-9.]+)(ms|s|m)\)',log.read_text()):
     duration=float(duration)*({'ms':.001,'s':1,'m':60}[unit]);module=module.split(':')[0]
     causes={i for i in active if module in footprint(plans[i].get('module',''))}or charged
     for i in causes:weights[i]+=duration/len(causes)
     jobs.append(dict(module=module,reported_seconds=duration,charged_folds=sorted(causes)))
   total=sum(weights.values())
   if total:
    for i,weight in weights.items():costs[i]+=seconds*weight/total
   else:
    for i in charged:costs[i]+=seconds/len(charged)
   receipts.append(dict(receipt=str(receipt),wall_seconds=seconds,module_timings=jobs,timing_log_hash_matches_receipt=authenticated,fallback_equal_allocation=not bool(total)))
 values=[costs[i]for i in accepted]
 return dict(policy_version=2,import_graph_sha256=hashlib.sha256(json.dumps(imports or{},sort_keys=True).encode()).hexdigest(),policy='Lake wall time allocated in proportion to logged built/failed module durations, split among finally accepted folds whose import fan-out reaches that module; failed-restored-only modules and unlogged work shared across active accepted folds',receipts=receipts,total_rebuild_seconds=sum(r['wall_seconds']for r in receipts),rebuild_count=len(receipts),per_fold_seconds=dict(costs),median_seconds=statistics.median(values)if values else None,average_seconds=sum(values)/len(values)if values else None)

def certify(base):
 result=load(base/'pilot-result.json');trial=pathlib.Path(result['result']);status=load(trial/'status.json')
 published=bool(status.get('published'))
 plans=load(trial/'source-plan.json')['changes']if(trial/'source-plan.json').exists()else[];accepted={p['lemma']for p in plans}if published else set()
 cohort=set()
 for p in base.glob('pilot-selected-*.json'):cohort.update(x['lemma']for x in load(p))
 retries=set();rejected=set(status.get('compiler_failed_commands',[]))
 for p in [*base.glob('recovery-*.json'),*base.glob('pilot-*/rounds/*/failure-triage.json'),*base.glob('pilot-*/failure-triage.json')]:
  recovery=load(p);retries.update(recovery.get('typed_retry',[]));rejected.update(recovery.get('suspects',[]))
 restoration_records={r['lemma']:r for r in result.get('restored',[])}
 for f in sorted(base.glob('pilot-*/status.json')):
  restoration_records.update((r['lemma'],r)for r in load(f).get('restored_commands',[]))
 if published:
  selected=base/('pilot-selected-'+trial.name+'.json')
  initial=trial/'rounds/0/source-plan.json'
  # A published resource-sized subset does not restore unselected commands.
  # Old receipts without either selection retain their historical full-cohort interpretation.
  attempted={p['lemma']for p in load(selected)}if selected.exists()else({p['lemma']for p in load(initial)['changes']}if initial.exists()else cohort)
  restored=(((attempted-accepted)|set(restoration_records))&cohort)-accepted
 else:restored=set(restoration_records)&cohort
 held=cohort-accepted-restored
 result['restored']=[restoration_records[i]for i in sorted(restored)if i in restoration_records]
 from stage2.transaction import M
 input_path=M/base.name/'input.json'
 imports={m['module']:m['imports']for m in load(input_path)['modules']}if input_path.exists()else None
 cost=ledger(base,accepted,imports)
 if not published:
  result.update(passed=False,commands=0,cohort=len(cohort),failed_commands=len(restored),failure_rate=len(restored)/len(cohort),restore_rate=len(restored)/len(cohort),retry_commands=len(retries&cohort),retry_rate=len(retries&cohort)/len(cohort),compiler_rejected_commands=len(rejected&cohort),restored_commands=sorted(restored),held_incomplete_commands=sorted(cohort-restored),failure_policy='ultimately restored after all fallback forms; incomplete resource-held commands are separate',cost=cost,rebuilds=cost['rebuild_count'],actual_tokens=0,s1_estimate=0,scale_admitted=False,scale_quality_admitted=False,scale_cost_admitted=False,scale_cost_limit_seconds=None)
  atomic(base/'pilot-result.json',result);return result
 result.update(failed_commands=len(restored),held_incomplete_commands=sorted(held),scale_quality_admitted=not held and len(restored)/len(cohort)<.2 and result['actual_tokens']>0,scale_cost_admitted=cost['average_seconds']<=2*cost['median_seconds'],commands=len(accepted),cohort=len(cohort),compiler_rejected_commands=len(rejected&cohort),retry_commands=len(retries&cohort),retry_rate=len(retries&cohort)/len(cohort),restored_commands=sorted(restored),restore_rate=len(restored)/len(cohort),failure_rate=len(restored)/len(cohort),failure_policy='ultimately restored after all fallback forms; incomplete resource-held commands are separate',cost=cost,rebuilds=cost['rebuild_count'],scale_cost_limit_seconds=2*cost['median_seconds'],scale_admitted=not held and len(restored)/len(cohort)<.2 and result['actual_tokens']>0 and cost['average_seconds']<=2*cost['median_seconds'])
 atomic(base/'pilot-result.json',result);return result
if __name__=='__main__':
 import sys
 from stage2.transaction import G
 print(json.dumps(certify(G/sys.argv[1])),flush=True)
