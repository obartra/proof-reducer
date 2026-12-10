"""Receipt-derived amortized compiler cost; shared rebuilds are allocated explicitly."""
import collections,json,pathlib,statistics
from stage1.runtime import atomic

def load(p):return json.loads(p.read_text())
def ledger(base,accepted):
 costs=collections.defaultdict(float);receipts=[]
 for trial in sorted(base.glob('pilot-*')):
  if not trial.is_dir():continue
  previous={}
  for number,receipt in enumerate(sorted((trial/'evidence').glob('*build-closure.json'))):
   row=load(receipt);seconds=row.get('wall_seconds',0)
   source=trial/'rounds'/str(number)/'source-plan.json'
   if not source.exists():source=trial/'source-plan.json'
   if not source.exists():continue
   plans={p['lemma']:p for p in load(source)['changes']}
   changed={i for i,p in plans.items() if previous.get(i)!=p}&accepted
   active=set(plans)&accepted
   charged=changed or active or accepted
   for i in charged:costs[i]+=seconds/len(charged)
   receipts.append(dict(receipt=str(receipt),wall_seconds=seconds,charged_folds=sorted(charged)))
   previous=plans
 values=[costs[i]for i in accepted]
 return dict(policy='Lake wall time allocated to changed finally accepted folds per rebuild; restoration-only work shared across active accepted folds',receipts=receipts,total_rebuild_seconds=sum(r['wall_seconds']for r in receipts),rebuild_count=len(receipts),per_fold_seconds=dict(costs),median_seconds=statistics.median(values)if values else None,average_seconds=sum(values)/len(values)if values else None)

def certify(base):
 result=load(base/'pilot-result.json');trial=pathlib.Path(result['result']);status=load(trial/'status.json')
 if not status.get('published'):raise ValueError('pilot is not published')
 plans=load(trial/'source-plan.json')['changes'];accepted={p['lemma']for p in plans}
 cohort=set()
 for p in base.glob('pilot-selected-*.json'):cohort.update(x['lemma']for x in load(p))
 retries=set();rejected=set(status.get('compiler_failed_commands',[]))
 for p in [*base.glob('recovery-*.json'),*base.glob('pilot-*/rounds/*/failure-triage.json'),*base.glob('pilot-*/failure-triage.json')]:
  recovery=load(p);retries.update(recovery.get('typed_retry',[]));rejected.update(recovery.get('suspects',[]))
 restored=cohort-accepted;cost=ledger(base,accepted)
 result.update(commands=len(accepted),cohort=len(cohort),compiler_rejected_commands=len(rejected&cohort),retry_commands=len(retries&cohort),retry_rate=len(retries&cohort)/len(cohort),restored_commands=sorted(restored),restore_rate=len(restored)/len(cohort),failure_rate=len(restored)/len(cohort),failure_policy='ultimately restored after all fallback forms',cost=cost,rebuilds=cost['rebuild_count'],scale_cost_limit_seconds=2*cost['median_seconds'],scale_admitted=len(restored)/len(cohort)<.2 and result['actual_tokens']>0)
 atomic(base/'pilot-result.json',result);return result
if __name__=='__main__':
 import sys
 from stage2.transaction import G
 print(json.dumps(certify(G/sys.argv[1])),flush=True)
