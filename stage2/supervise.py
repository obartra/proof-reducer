"""Bounded supervisor; external disconnects fail closed, without internal fallback."""
import json,os,pathlib,signal,subprocess,sys,time,shutil
from stage1.runtime import process_tree_rss,atomic
from stage1.volume_guard import VolumeUnavailable
from stage2.paths import volume_policy
from stage2.transaction import G,R
from stage2.scheduling import run_deadline
project=sys.argv[1];label=sys.argv[2]if len(sys.argv)>2 else'pilot';log=G/(project+'-'+label+'-controller.log');deadline=run_deadline();policy=volume_policy()
if policy:policy.check(G)
with log.open('xb')as f:
 p=subprocess.Popen([sys.executable,'-u','-m',os.environ.get('STAGE2_DRIVER','stage2.pilot'),project,label,*sys.argv[3:]],cwd=R,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
 state=dict(pid=p.pid,project=project,started=time.time(),minimum_free=shutil.disk_usage(G).free,peak_rss=0,status='running',log=str(log));stopped=None;nextsave=0
 while p.poll()is None:
  now=time.time();problem=None
  try:free=policy.check(G)if policy else shutil.disk_usage(G).free
  except (VolumeUnavailable,OSError)as error:free=0;problem=repr(error)
  rss=process_tree_rss(os.getpid())*1024;state.update(wall_seconds=now-state['started'],free=free,minimum_free=min(free,state['minimum_free']),peak_rss=max(rss,state['peak_rss']))
  if policy:state['minimum_internal_free']=policy.minimum_internal_free
  threshold=policy.external_floor+policy.reserve+1_000_000_000 if policy else 27_000_000_000
  if stopped is None and(problem or free<=threshold or rss>36*1024**3 or now>=deadline):
   state['stop_reason']=dict(error=problem,free=free,rss=rss,deadline=deadline,at=now);p.send_signal(signal.SIGTERM);stopped=now
  if stopped and now-stopped>120 and p.poll()is None:
   # Kill all owned compiler descendants even if the Python controller is stuck.
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
  if now>=nextsave and not problem:
   try:atomic(G/(project+'-'+label+'-job.json'),state)
   except (VolumeUnavailable,OSError):pass
   nextsave=now+5
  time.sleep(.5)
 exit_code=p.returncode if stopped is None else(p.returncode or 2)
 state.update(status='done',exit_code=exit_code,finished=time.time())
 try:
  if policy:policy.check(G)
  state['free_after']=shutil.disk_usage(G).free
  if policy:state['minimum_internal_free']=policy.minimum_internal_free
  atomic(G/(project+'-'+label+'-job.json'),state)
 except (VolumeUnavailable,OSError):pass
print(json.dumps(state),flush=True)
raise SystemExit(exit_code)
