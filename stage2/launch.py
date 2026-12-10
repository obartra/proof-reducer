"""Freeze runtime sources and reader binaries before an unattended transaction."""
import datetime,fcntl,hashlib,json,os,pathlib,shutil,subprocess,sys,time
from stage1.runtime import atomic
from stage2.transaction import G,R
from stage2.scheduling import run_deadline
from stage2.paths import volume_policy
project,label=sys.argv[1:3];args=sys.argv[3:]
deadline=run_deadline()
if not 0<deadline-time.time()<=8*3600+1:raise ValueError('continuation must fit an eight-hour window')
os.environ['STAGE2_DEADLINE_UTC']=datetime.datetime.fromtimestamp(deadline,datetime.timezone.utc).isoformat()
policy=volume_policy()
if policy:policy.check(G)
with(G/'heavy.lock').open('a')as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 required=policy.external_floor+policy.reserve+2_000_000_000 if policy else 28_000_000_000
 free=policy.check(G) if policy else shutil.disk_usage(G).free
 atomic(G/(project+'-'+label+'-runtime-admission.json'),dict(at=time.time(),free_bytes=free,required_bytes=required,admitted=free>required,deadline_utc=os.environ['STAGE2_DEADLINE_UTC']))
 if free<=required:raise RuntimeError('runtime copy admission refused: '+str(free)+' free <= '+str(required)+' required')
 root=G/('runtime-'+project+'-'+label);root.mkdir();manifest=[]
 for base in('stage1','stage2'):
  for p in(R/base).rglob('*'):
   if p.is_file()and p.suffix in('.py','.lean','.toml')and'__pycache__'not in str(p):
    out=root/p.relative_to(R);out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,out);manifest.append(dict(path=str(p.relative_to(R)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 (root/'docs/evidence').mkdir(parents=True);(root/'docs/evidence/stage2-measure-2026-12-05').symlink_to(R/'docs/evidence/stage2-measure-2026-12-05',target_is_directory=True)
 (root/'runtime-bin').mkdir()
 for version in('4.34.1','4.35.0'):
  src=G/('cache-'+version)/'reader';dest=root/'runtime-bin'/('reader-'+version)
  subprocess.run(['/bin/cp','-c','-p',str(src),str(dest)],check=True);manifest.append(dict(path=str(dest.relative_to(root)),sha256=hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()))
 atomic(root/'source-binding.json',dict(at=time.time(),deadline_utc=os.environ['STAGE2_DEADLINE_UTC'],files=manifest))
with(G/(project+'-'+label+'-launch.log')).open('xb')as log:
 env=dict(os.environ,STAGE2_RUN_ROOT=str(G),PYTHONPYCACHEPREFIX=str(root/'pycache'))
 if policy:
  temporary=G/'temporary';policy.check(temporary);temporary.mkdir(exist_ok=True)
  env.update(TMPDIR=str(temporary),XDG_CACHE_HOME=str(G/'xdg-cache'))
 p=subprocess.Popen(['/usr/bin/caffeinate','-dimsu','/usr/bin/nohup',sys.executable,'-u','-m','stage2.supervise',project,label,*args],cwd=root,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=env)
atomic(G/(project+'-'+label+'-launch.json'),dict(pid=p.pid,at=time.time(),cwd=str(root),source_binding_sha256=hashlib.sha256((root/'source-binding.json').read_bytes()).hexdigest()))
print(project,label,'supervisor',p.pid,'runtime',root,flush=True)
