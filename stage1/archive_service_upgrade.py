"""One-off service upgrade at a completed transaction boundary, never mid-build."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from .archive_service_install import install,digest,freeze_runtime
from .runtime import atomic
from .volume_guard import active

def load(p):return json.loads(Path(p).read_text())

def maintenance_control(ctl,candidate_running,draining=False,quiesce_all=False):
    result=dict(ctl,enabled=dict(ctl['enabled']))
    if quiesce_all:
        if not candidate_running or draining:
            result['enabled']={name:False for name in result['enabled']}
        return result
    result['enabled']['class-b']=False
    if not candidate_running or draining:result['enabled']['replay']=False
    return result

def run(source,new_config,epoch):
    cfg=load(new_config);os.environ.update(cfg['environment']);root=Path(cfg['root']);guard=active();guard.check(root)
    freeze_runtime(source,Path(cfg['runtime']))
    intent=root/('upgrade-'+epoch+'-intent.json');progress=root/('upgrade-'+epoch+'-progress.json');control=root/'control.json';queue=load(cfg['queue_file']);component=Path(queue['component'])
    if intent.exists():original=load(intent)
    else:
        original=dict(control=load(control),component=load(component),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip(),prior_plist_sha256=digest(Path.home()/'Library/LaunchAgents/org.proofreducer.rharchive.plist'),prior_scheduler_pid=load(root/'status.json')['pid'])
        if cfg.get('quiesce_all_jobs'):original['job_configs']={str(path):load(path)for path in queue.values()}
        atomic(intent,original)
    # Existing transaction has already read its config. This dependency blocks
    # the next one, allowing the running Lean process to finish and checkpoint.
    paths=list(original.get('job_configs',{}))or[str(component)]
    for path in paths:
        jc=load(path);jc['after']='service-maintenance-boundary';atomic(Path(path),jc)
    if not cfg.get('quiesce_all_jobs'):
        ctl=load(control);ctl['enabled']['class-b']=False;atomic(control,ctl)
    until=time.monotonic()+12*3600;empty_since=None;draining=False
    while True:
        guard.check(root)
        rows=subprocess.check_output(['/bin/ps','-axo','command='],text=True).splitlines()
        candidates=[x for x in rows if' -m stage1.archive_job 'in x and any(path in x for path in paths)]
        replays=[x for x in rows if' -m stage1.archive_parallel 'in x and str(root)+'/replay'in x]
        desired=maintenance_control(load(control),bool(candidates),draining,bool(cfg.get('quiesce_all_jobs')))
        if desired!=load(control):atomic(control,desired)
        if not candidates:draining=True
        running=candidates+replays
        atomic(progress,dict(phase='waiting-transaction-boundary',active_processes=running,replay_kept_running=not draining,observed_at=time.time()))
        if running:empty_since=None
        elif empty_since is None:empty_since=time.monotonic()
        elif time.monotonic()-empty_since>=20:break
        if time.monotonic()>=until:raise RuntimeError('upgrade boundary wait exceeded 12 hours; inspect before resuming')
        time.sleep(5)
    label='gui/'+str(os.getuid())+'/org.proofreducer.rharchive';atomic(progress,dict(phase='replacing-stopped-supervisor',observed_at=time.time()))
    loaded=subprocess.run(['/bin/launchctl','print',label],capture_output=True)
    if loaded.returncode==0:subprocess.run(['/bin/launchctl','bootout',label],check=True)
    # launchctl may return before its signalled bootstrap has fully reaped its
    # children. Wait only for our known scheduler, not other machine work.
    for _ in range(60):
        prior=subprocess.run(['/bin/ps','-p',str(original['prior_scheduler_pid']),'-o','command='],capture_output=True,text=True).stdout
        if' -m stage1.archive_service serve 'not in prior:break
        time.sleep(1)
    else:raise RuntimeError('old scheduler did not stop')
    # bootout is asynchronous: an idle bootstrap can still be completing a
    # bounded sleep after its compiler descendants have already exited.
    for _ in range(120):
        loaded=subprocess.run(['/bin/launchctl','print',label],capture_output=True)
        if loaded.returncode:break
        atomic(progress,dict(phase='waiting-launchd-unload',observed_at=time.time()))
        time.sleep(1)
    else:raise RuntimeError('launchd agent did not finish unloading')
    if cfg.get('maintenance_checks'):
        env=dict(os.environ,**cfg['environment'],PYTHONPATH=str(source),PYTHONDONTWRITEBYTECODE='1',STAGE1_TEST_ARCHIVE_NATIVE='1')
        logpath=root/'local-checks'/('upgrade-'+epoch+'-native.log')
        if logpath.exists():logpath=logpath.with_name(logpath.stem+'-'+str(time.time_ns())+'.log')
        began=time.monotonic()
        with logpath.open('xb')as log:
            subprocess.run(cfg['maintenance_checks'],cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
        atomic(root/'checkpoints'/('upgrade-'+epoch+'-maintenance-'+str(time.time_ns())+'.json'),dict(argv=cfg['maintenance_checks'],log=str(logpath),log_sha256=digest(logpath),wall_seconds=time.monotonic()-began,passed=True))
    receipt=install(source,new_config,load=False,epoch=epoch,replace_config=True)
    for path,jc in original.get('job_configs',{str(component):original['component']}).items():atomic(Path(path),jc)
    ctl=original['control'];ctl['enabled']['class-b']=bool(cfg.get('enable_class_b_after_upgrade'))
    ctl['enabled'].update(cfg.get('enable_services_after_upgrade',{}));atomic(control,ctl)
    subprocess.run(['/bin/launchctl','bootstrap','gui/'+str(os.getuid()),receipt['plist']],check=True)
    atomic(progress,dict(phase='complete',installation=receipt,observed_at=time.time(),interrupted_builds=0))
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--epoch',required=True);a=p.parse_args();run(a.source,a.config,a.epoch)

if __name__=='__main__':main()
