"""Persistent idle-aware archive scheduler; launchd owns its lifetime.

One scheduler holds the shared heavy lock. Baseline replay reserves workers
first; independent candidate transactions run concurrently within RSS admission.
Only guarded external paths receive job state, receipts, caches or compiler data.
"""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

from .archive_scheduler import idle_seconds,policy_decision,replay_capacity,replay_eta_seconds,candidate_reserve,build_reserve,candidate_slots,rss_action,descendant_groups,job_claims,claims_overlap,heavy_lock,vnode_capacity,vnode_admitted,GIB
from .archive_job import next_transaction
from .runtime import atomic,process_tree_rss,sha
from .volume_guard import active,VolumeUnavailable

def load(p,default=None):
    try:return json.loads(Path(p).read_text())
    except FileNotFoundError:
        if default is None:raise
        return default

def stop_process(p):
    if p is not None and p.poll()is None:
        p.terminate()

def format_status(status,which):
    age=time.time()-status.get('timestamp',0)
    if which=='replay':
        r=status.get('replay',{});rate=r.get('seconds_per_module');eta=r.get('eta_utc')or'pending measurement'
        measured=f'{rate:.3f} s/module'if rate else'rate pending'
        return f"replay {r.get('checked_modules','?')}/{r.get('required_modules','?')} | {measured} | ETA {eta} | workers {r.get('active_workers',0)} | {status.get('policy')} | age {age:.0f}s"
    j=status.get('jobs',{}).get(which,{})
    if which=='profile':
        return f"profile {j.get('phase','not admitted')} | experiments {j.get('completed_experiments',0)}/{j.get('total_experiments','?')} | workers {j.get('workers',0)} | wait {j.get('blocked_reason')or'-'} | age {age:.0f}s"
    return f"{which} {j.get('phase','not admitted')} | built {j.get('built',0)}/{j.get('total','?')} | replayed {j.get('replayed',0)}/{j.get('total','?')} | {j.get('module')or'-'} | workers {j.get('workers',0)} | wait {j.get('blocked_reason')or'-'} | age {age:.0f}s"

def serve(cfg):
    os.environ.update(cfg['environment']);root=Path(cfg['root']);guard=active()
    if guard is None:raise ValueError('external volume required')
    guard.check(root,need=128*1024**2)
    singleton=(root/'scheduler.lock').open('a');fcntl.flock(singleton,fcntl.LOCK_EX|fcntl.LOCK_NB)
    lock,_=heavy_lock();fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);fd=lock.fileno()
    runtime=Path(cfg['runtime']);identity=load(runtime/'identity.json')
    rss_root=int(os.environ.get('STAGE1_SCHEDULER_RSS_ROOT',str(os.getpid())))
    if rss_root not in (os.getpid(),os.getppid()):raise ValueError('RSS root must be scheduler or its bootstrap parent')
    for rel,digest in identity['files'].items():
        if sha(runtime/rel)!=digest:raise ValueError('frozen service runtime changed: '+rel)
    env=dict(os.environ,PYTHONPATH=str(runtime),PYTHONDONTWRITEBYTECODE='1')
    control=root/'control.json';baseline_control=root/'replay-control.json';replay=None;jobs={}
    stop=False;last_write=0;last_idle=0;idle=None;last_tick=time.monotonic();last_hour=0;peak=0;minimum_internal=10**30;minimum_external=10**30
    mix_path=Path(cfg.get('idle_mix_file',str(root/'idle-mix.json')));guard.check(mix_path)
    mix=load(mix_path,dict(active_seconds=0.,idle_seconds=0.))
    memory=load(root/'memory-policy.json',{});memory.pop('hold_for_transaction',None)
    vnodes={}
    memory.setdefault('worker_cap',4);memory['chunk_size']=4
    retry_after={};last_reason=None;replay_stopping=False;cached_jobs={};cache_at=0;last_started={}
    epoch_started=datetime.datetime.now(datetime.timezone.utc).isoformat();first_status=True
    previous_replay=load(Path(cfg['previous_replay_out'])/'progress.json',{})if cfg.get('previous_replay_out')else{}
    def terminate(p,reason):
        if p is None or p.poll()is not None:return
        # Signal before external evidence I/O, which can stall on a sick drive.
        stop_process(p)
        try:atomic(root/'events'/(str(time.time_ns())+'-stop-request.json'),dict(sender_pid=os.getpid(),target_pid=p.pid,signal='SIGTERM',reason=reason,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        except(OSError,VolumeUnavailable):pass
    def signal_stop(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGTERM,signal_stop);signal.signal(signal.SIGINT,signal_stop)
    def launch(argv,label):
        guard.check(root,need=128*1024**2)
        # Popen duplicates stdout/stderr. Close our parent copy immediately;
        # retaining every transaction log exhausted descriptors on long runs.
        with(root/'logs'/(str(time.time_ns())+'-'+label+'.log')).open('xb')as log:
            return subprocess.Popen(argv,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,pass_fds=(fd,),start_new_session=True)
    def replay_control(n):
        pubs=list(cfg.get('publications',[]))
        for name,path in cfg.get('jobs',{}).items():
            jc=load(path)
            if name in jobs and jobs[name]['phase']=='publish':continue
            if(Path(jc['records'])/'PUBLISHED.json').is_file():pubs.append(jc['publication'])
        desired=dict(workers=n,chunk_size=memory['chunk_size'],publications=list(dict.fromkeys(pubs)))
        if load(baseline_control,{})!=desired:atomic(baseline_control,desired)
    def job_reserve(name,row,jc):
        context=cfg.get('context_counts',{}).get(row['module'],186200)if row['module']else 186200
        reserve=candidate_reserve(row['phase'],context)+memory.get('extra_candidate_reserves',{}).get(name,0)
        if jc.get('build_control')and row['phase']=='build':
            reserve=build_reserve(jc,row['module'])+memory.get('extra_candidate_reserves',{}).get(name,0)
            pooled=load(Path(jc['records'])/'build-pool-status.json',{})
            reserve=max(reserve,pooled.get('reserve_bytes',0))
        if name in jobs:reserve=max(reserve,process_tree_rss(jobs[name]['process'].pid)*1024)
        return reserve
    def job_workers(name):
        if name not in jobs:return 0
        jc=load(cfg['jobs'][name])
        if jc.get('build_control')and jobs[name]['phase']=='build':
            return max(1,load(Path(jc['records'])/'build-pool-status.json',{}).get('workers',0))
        return 1
    watchdog_stop=threading.Event();emergency=threading.Event();watch_peak=[0]
    def watch_rss():
        # Volume identity checks can block for ten seconds. Keep the aggregate
        # memory stop independent of those checks and all external log writes.
        while not watchdog_stop.wait(.5):
            resident=process_tree_rss(rss_root)*1024;watch_peak[0]=max(watch_peak[0],resident)
            if cfg.get('vnode_guard'):
                try:
                    sample=vnode_capacity();vnodes.update(sample)
                    if sample['free']<20_000:
                        for j in list(jobs.values()):stop_process(j['process'])
                    if sample['free']<10_000:stop_process(replay)
                except(OSError,ValueError,subprocess.SubprocessError):
                    for j in list(jobs.values()):stop_process(j['process'])
                    stop_process(replay)
            if resident<34*GIB:continue
            emergency.set()
            for j in list(jobs.values()):stop_process(j['process'])
            stop_process(replay)
            rows=[tuple(map(int,line.split()))for line in subprocess.check_output(['/bin/ps','-axo','pid=,ppid=,pgid='],text=True).splitlines()]
            groups=descendant_groups(rss_root,rows)-{os.getpgrp()}
            # Lean has separate sessions from its Python driver. Stop those too
            # so an admission syscall cannot defer the hard RSS response.
            for group in groups:
                try:os.killpg(group,signal.SIGTERM)
                except ProcessLookupError:pass
            try:atomic(root/'events'/(str(time.time_ns())+'-rss-watchdog.json'),dict(sender_pid=os.getpid(),rss_bytes=resident,groups=sorted(groups),signal='SIGTERM',reason='34 GiB emergency before 36 GiB hard limit'))
            except(OSError,VolumeUnavailable):pass
            break
    watcher=threading.Thread(target=watch_rss,daemon=True);watcher.start()
    try:
        while not stop:
            now=time.monotonic();elapsed=min(60,now-last_tick);last_tick=now
            if cfg.get('queue_file'):cfg['jobs']=load(cfg['queue_file'])
            try:external=guard.check(root,need=128*1024**2)
            except VolumeUnavailable as exc:
                last_reason=str(exc)
                for j in jobs.values():terminate(j['process'],last_reason)
                terminate(replay,last_reason);raise
            import shutil
            internal=shutil.disk_usage(Path.home()).free;minimum_internal=min(minimum_internal,internal);minimum_external=min(minimum_external,external)
            if now-last_idle>=15:
                try:idle=idle_seconds()
                except(ValueError,subprocess.SubprocessError):idle=None
                last_idle=now
            decision=policy_decision(idle);limit=decision['workers'];mix['idle_seconds'if limit==4 else'active_seconds']+=elapsed
            resident=process_tree_rss(rss_root)*1024;peak=max(peak,resident,watch_peak[0])
            if emergency.is_set()or rss_action(resident,bool(jobs))=='stop all below hard limit':
                last_reason='aggregate RSS emergency stop below 36 GiB'
                for j in jobs.values():terminate(j['process'],last_reason)
                terminate(replay,last_reason);raise VolumeUnavailable(last_reason)
            ctl=load(control);enabled=ctl.get('enabled',{})
            for name,j in list(jobs.items()):
                p=j['process']
                if p.poll()is None:continue
                code=p.returncode
                atomic(root/'events'/(str(time.time_ns())+'-transaction-exit.json'),dict(service=name,phase=j['phase'],module=j['module'],exit_code=code,wall_seconds=now-j['began'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
                state=load(Path(load(cfg['jobs'][name])['records'])/'service-state.json',{})
                unexplained=code==75 and state.get('pause_reason')=='SIGTERM received'and not j['stopping']
                intrinsic_rss=code==75 and 'GiB aggregate RSS exceeded'in state.get('pause_reason','')
                if code==75 and not(unexplained or intrinsic_rss):retry_after[name]=now+60
                elif code:enabled[name]=False;ctl['enabled']=enabled;atomic(control,ctl)
                del jobs[name];cache_at=0
            if replay is not None and replay.poll()is not None:
                progress=load(Path(cfg['replay_out'])/'progress.json',{});why=progress.get('error','')or''
                expected=any(x in why for x in ('SIGTERM','free-space','free space','RSS','volume unavailable','external','chunk time budget'))
                unexplained='SIGTERM'in why and not replay_stopping
                if(replay.returncode and not expected)or unexplained:
                    enabled['replay']=False;ctl['enabled']=enabled;atomic(control,ctl);last_reason='unexpected replay exit; automatic restart latched off'
                elif progress.get('status')=='complete':enabled['replay']=False;ctl['enabled']=enabled;atomic(control,ctl)
                retry_after['replay']=now+(300 if why else 30);replay=None;replay_stopping=False
            if now-cache_at>=15 or set(cached_jobs)!=set(cfg.get('jobs',{})):
                cached_jobs={}
                for name,path in cfg.get('jobs',{}).items():
                    jc=load(path);records=Path(jc['records']);phase,module=next_transaction(jc)
                    built=load(records/'build-progress.json',dict(modules={}))
                    plan=load(records/'plan.json');state=load(records/'service-state.json',{})
                    replayed=0;dbpath=records/'rebuilt-replay.sqlite3'
                    if dbpath.exists():
                        import sqlite3
                        db=sqlite3.connect('file:'+str(dbpath)+'?mode=ro',uri=True);replayed=db.execute('SELECT COUNT(*) FROM checked').fetchone()[0];db.close()
                    cached_jobs[name]=dict(phase=phase,module=module,built=len(built['modules']),replayed=replayed,total=len(plan['rebuild_modules']),state=state)
                    if jc.get('kind')=='replay-profile':
                        pp=load(records/'profile-progress.json',{})
                        cached_jobs[name].update(completed_experiments=len(pp.get('done',{})),total_experiments=len(plan['experiments']))
                cache_at=now
            job_status={name:dict(row,workers=job_workers(name))for name,row in cached_jobs.items()}
            for name,j in jobs.items():
                if not enabled.get(name,False)and not j['stopping']:
                    terminate(j['process'],'candidate stop control');j['stopping']=True
            # Memory pressure stops candidate work first, protecting the replay
            # floor. The 34 GiB aggregate stop remains below the hard 36 GiB cap.
            if rss_action(resident,bool(jobs))=='candidate yields to replay':
                name=max(jobs,key=lambda n:jobs[n]['began']);j=jobs[name]
                if not j['stopping']:
                    last_reason='candidate yields memory to reserved replay workers'
                    terminate(j['process'],last_reason);j['stopping']=True
                    extra=memory.setdefault('extra_candidate_reserves',{});extra[name]=extra.get(name,0)+2*GIB
                    atomic(root/'memory-policy.json',memory)
            demand=[job_reserve(name,row,load(cfg['jobs'][name]))for name,row in cached_jobs.items()if enabled.get(name,False)and row['phase']not in ('published','failed','aborted-canary','paused-time-admission')]
            baseline_limit=replay_capacity(limit,enabled.get('replay',False),demand)
            if cfg.get('b_priority'):baseline_limit=int(enabled.get('replay',False))
            # Resource holds are explicit safety exceptions, never a candidate
            # reservation or activity policy silently assigning replay zero.
            if memory.get('memory_hold'):baseline_limit=0;last_reason='explicit replay memory hold'
            replay_control(baseline_limit)
            rp=load(Path(cfg['replay_out'])/'progress.json',previous_replay)
            active_replay=rp.get('active_workers',0)if replay else 0
            mix['wall_seconds']=mix.get('wall_seconds',0)+elapsed
            mix['replay_worker_seconds']=mix.get('replay_worker_seconds',0)+elapsed*active_replay
            running={name:job_reserve(name,j,load(cfg['jobs'][name]))for name,j in jobs.items()}
            if cfg.get('b_priority'):
                for name,path in cfg.get('jobs',{}).items():
                    jc=load(path)
                    if not jc.get('build_control'):continue
                    others={n:v for n,v in running.items()if n!=name}
                    requested=min(3 if limit==4 else 1,max(0,limit-baseline_limit-len(others)))
                    desired=dict(workers=requested,memory_bytes=max(0,int(33*GIB-baseline_limit*7.25*GIB-sum(others.values()))))
                    if load(jc['build_control'],{})!=desired:atomic(Path(jc['build_control']),desired)
            ready=[];blocks={};claims={name:job_claims(load(cfg['jobs'][name]),j['phase'])for name,j in jobs.items()}
            for name in sorted(cfg.get('jobs',{}),key=lambda n:({'class-b':0,'profile':1}.get(n,2),last_started.get(n,0))if cfg.get('b_priority')else(0,last_started.get(n,0))):
                if name in jobs:continue
                jc=load(cfg['jobs'][name]);row=job_status[name];phase=row['phase']
                if not enabled.get(name,False):blocks[name]='disabled';continue
                if phase in ('published','failed','aborted-canary','paused-time-admission'):continue
                if phase=='awaiting-source-references':blocks[name]='source-reference publication admission';continue
                dependency=jc.get('after')
                if dependency and job_status.get(dependency,{}).get('phase')!='published':blocks[name]='explicit dependency: '+dependency;continue
                if now<retry_after.get(name,0):blocks[name]='resource retry cooldown';continue
                own=job_claims(jc,phase)
                if any(claims_overlap(own,x)for x in claims.values()):blocks[name]='shared writable path';continue
                reserve=job_reserve(name,row,jc);ready.append((name,reserve))
            running_slots=dict(running)
            for name in running:
                for index in range(1,job_workers(name)):running_slots[name+'-slot-'+str(index)]=0
            admitted=candidate_slots(limit,max(baseline_limit,active_replay),running_slots,ready)
            for name,reserve in ready:
                if name not in admitted:blocks[name]='worker/RSS admission after reserving replay';continue
                jc=load(cfg['jobs'][name]);row=job_status[name];own=job_claims(jc,row['phase'])
                if any(claims_overlap(own,x)for x in claims.values()):blocks[name]='shared writable path';continue
                if resident>=32.5*GIB:blocks[name]='aggregate RSS pressure';continue
                context=cfg.get('context_counts',{}).get(row['module'],186200)if row['phase']in ('build','replay','audit','profile')else 0
                if cfg.get('vnode_guard')and not vnode_admitted(vnodes.get('free',0),context):blocks[name]='vnode capacity admission';continue
                guard.check(jc['workspace']if Path(jc['workspace']).exists()else Path(jc['workspace']).parent,need=cfg.get('candidate_growth_budget',8*GIB))
                p=launch([sys.executable,'-B','-m','stage1.archive_job','--config',str(cfg['jobs'][name]),'--scheduler-lock-fd',str(fd)],name)
                jobs[name]=dict(process=p,phase=row['phase'],module=row['module'],began=now,stopping=False);claims[name]=own;last_started[name]=now
            if enabled.get('replay',False)and replay is None and now>=retry_after.get('replay',0)and resident<32.5*GIB and rp.get('status')!='complete':
                argv=[sys.executable,'-B','-m','stage1.archive_parallel','--persistent','--strict-workers','--scheduler-lock-fd',str(fd),'--project',cfg['replay_project'],'--baseline-run',cfg['baseline_run'],'--toolchain',cfg['toolchain'],'--out',cfg['replay_out'],'--control',str(baseline_control),'--workers','4','--worker-reserve-gib','7.25','--chunk-size','16','--chunk-seconds','10800']
                replay=launch(argv,'baseline-replay')
            if not enabled.get('replay',False)and replay is not None and not replay_stopping:terminate(replay,'replay stop control');replay_stopping=True
            if now-last_write>=15:
                total_mix=mix['active_seconds']+mix['idle_seconds'];fraction=mix['idle_seconds']/total_mix if total_mix else 0
                seconds=rp.get('worker_seconds_per_module')or cfg.get('prior_replay_worker_seconds',4*cfg.get('prior_replay_seconds_per_module',4.848778708815005))
                left=replay_eta_seconds(rp.get('remaining_modules',140677),seconds,mix)
                eta=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=left)if left is not None else None
                rp=dict(rp,eta_utc=eta.isoformat()if eta else None,eta_policy='current epoch observed replay workers and worker cost; future context/mix changes excluded')
                job_status={name:dict(row,workers=job_workers(name),blocked_reason=blocks.get(name))for name,row in cached_jobs.items()}
                decision.update(replay_requested=baseline_limit,replay_observed_workers=active_replay,candidate_workers={name:job_workers(name)for name in cached_jobs},candidate_blocked=blocks,rss_bytes=resident,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
                # Durable 15-second decision samples explain worker assignments,
                # HID transitions and every explicit wait without model polling.
                with(root/'scheduler-decisions.jsonl').open('a')as log:log.write(json.dumps(decision)+'\n');log.flush();os.fsync(log.fileno())
                status=dict(timestamp=time.time(),observed_utc=decision['utc'],policy=decision['reason']+':'+str(limit),hid_idle_seconds=idle,worker_limit=limit,replay=rp,jobs=job_status,total_running_workers=active_replay+sum(job_workers(n)for n in jobs),peak_rss_bytes=peak,rss_bytes=resident,minimum_internal_free=minimum_internal,minimum_external_free=minimum_external,internal_free=internal,external_free=external,idle_mix=dict(mix,idle_fraction=fraction),memory_policy=memory,vnodes=dict(vnodes),reason=last_reason,pid=os.getpid(),enabled=enabled,decision=decision)
                atomic(root/'status.json',status);atomic(mix_path,mix);last_write=now
                if first_status:
                    atomic(root/'milestones'/(runtime.name+'-start-'+str(time.time_ns())+'.json'),dict(started_utc=epoch_started,runtime_identity_sha256=sha(runtime/'identity.json'),status=status))
                    first_status=False
                if now-last_hour>=3600:atomic(root/'milestones'/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json'),status);last_hour=now
            if not enabled.get('replay',False)and not jobs and replay is None and not ready:break
            time.sleep(.5)
    finally:
        watchdog_stop.set();watcher.join(timeout=2)
        for j in jobs.values():terminate(j['process'],last_reason or'scheduler lifecycle stop')
        terminate(replay,last_reason or'scheduler lifecycle stop')
        children=[j['process']for j in jobs.values()]+([replay]if replay else[]);until=time.monotonic()+70
        while any(p.poll()is None for p in children)and time.monotonic()<until:time.sleep(.2)
        for p in children:
            if p.poll()is None:p.kill();p.wait()
        lock.close();singleton.close()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=['serve','status','stop','start']);p.add_argument('service',nargs='?',choices=['replay','component','class-b','profile','all'],default='all');p.add_argument('--config',type=Path,required=True);a=p.parse_args(argv);cfg=load(a.config)
    if a.operation=='serve':
        try:serve(cfg)
        except(VolumeUnavailable,BlockingIOError):raise SystemExit(75)
    elif a.operation=='status':
        status=load(Path(cfg['root'])/'status.json',{})
        for name in (['replay','component','class-b']if a.service=='all'else[a.service]):print(format_status(status,name))
    else:
        os.environ.update(cfg['environment']);guard=active();guard.check(cfg['root']);path=Path(cfg['root'])/'control.json';ctl=load(path)
        for name in (list(ctl['enabled'])if a.service=='all'else[a.service]):ctl['enabled'][name]=a.operation=='start'
        if a.operation=='start'and a.service in ('all','replay'):
            memory_path=Path(cfg['root'])/'memory-policy.json';memory=load(memory_path,{})
            if memory.get('memory_hold'):
                memory.pop('memory_hold');memory.update(worker_cap=1,chunk_size=1,cooldown_until=0,last_throttle=time.time());atomic(memory_path,memory)
        atomic(path,ctl);print(a.service+' '+('enabled'if a.operation=='start'else'checkpoint stop requested'))

if __name__=='__main__':main()
