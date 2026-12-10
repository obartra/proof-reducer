"""Read-only proposals and exact resource admissions; no copy or project build."""
import collections,fcntl,json,pathlib,shutil,sys,time
from stage1.runtime import atomic,copy_budget
from stage2.transaction import Transaction,G,load
from stage2.wrappers import plan
from stage2.paths import volume_policy
project=sys.argv[1];policy=volume_policy()
if policy:policy.check(G)
lock=(G/'heavy.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
t=Transaction(project);pilot=load(G/project/'pilot-result.json');trial=pathlib.Path(pilot['result']);accepted=[]
latest=G/project/'latest-result.json'
if latest.exists():trial=pathlib.Path(load(latest)['trial'])
if load(trial/'status.json').get('published'):
 accepted=load(trial/'source-plan.json')['changes'];t.seed_root=trial/'candidate';t.calibrate(trial)
proposal=plan(project,accepted);atomic(G/project/'wrapper-preflight-proposal.json',proposal)
clone,basis=copy_budget(t.seed_root,clone=True);free=t.runner.free(G);finalization=6_500_000_000 if project=='grh'else 1_500_000_000
floor=t.runner.minimum_free+11_000_000_000
admissions=[]
for p in proposal['plans']:
 estimate=t.estimate(accepted+[p],G/project/'preflight-only/candidate');growth=floor+estimate['prospective_growth_bytes']+finalization;copy=floor+clone;required=max(growth,copy)
 admissions.append(dict(name=p['name'],lemma=p['lemma'],tokens=p['saved_tokens'],required_free=required,copy_required=copy,build_and_gate_required=growth,free=free,shortfall=max(0,required-free),affected_modules=estimate['affected_modules_upper_bound']))
result=dict(at=time.time(),project=project,source_wrappers=proposal['inputs']['source_wrappers'],eligible=len(proposal['plans']),predicted_net_tokens=sum(p['saved_tokens']for p in proposal['plans']),skips=proposal['skips'],copy_basis=basis,copy_required=floor+clone,workspace_free=free,single_wrapper_admissions=admissions,no_copy_or_build=True)
atomic(G/project/'wrapper-preflight.json',result)
print(json.dumps({k:v for k,v in result.items()if k!='single_wrapper_admissions'}),flush=True)
resume=G/project/'pilot-resume-resource-held.json'
if project=='grh'and resume.exists()and not accepted:
 plans=load(resume);estimate=t.estimate(plans,G/project/'pilot-0003/candidate');free=shutil.disk_usage(G).free
 required=max(floor+clone,floor+estimate['prospective_growth_bytes']+finalization)
 row=dict(at=time.time(),commands=len(plans),required_free=required,actual_free=free,shortfall=max(0,required-free),admitted=free>required,copy_required=floor+clone,disk_plan=estimate,no_copy_or_build=True)
 atomic(G/project/'pilot-resume-admission.json',row);print(json.dumps({k:v for k,v in row.items()if k!='disk_plan'}),flush=True)
