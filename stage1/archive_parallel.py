"""Bounded parallel stock replay over immutable proof-owner modules.

One coordinator owns the shared heavy lock and the checkpoint database. Workers
never modify project artifacts. A workers=0 control drains chunks and releases
the heavy lock for a foreground build/audit. No internal fallback is allowed.
"""
import argparse
from collections import deque
import datetime
import fcntl
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import time
from .archive import connect
from .archive_cut import configure, require_pin, valid_replay
from .archive_kernel import ArchiveRunner, STOCK_SHA, completed, script, topological
from .runtime import atomic, sha, process_tree_rss, BudgetExceeded
from .volume_guard import active

GIB=1024**3


def worker_admission(requested, reserve_bytes, parent_bytes, soft_bytes=30*GIB):
    if not 0<=requested<=4 or reserve_bytes<=0:raise ValueError('invalid replay worker budget')
    return min(requested,max(0,int((soft_bytes-parent_bytes)//reserve_bytes)))


def memory_backoff(active_workers, resident_bytes):
    if resident_bytes<=30*GIB:return None
    if active_workers<=1:raise BudgetExceeded('single replay worker exceeds 30 GiB reserve; prefix retained')
    return active_workers-1


def commit_prefix(launch, error, receipt, db):
    source=Path(launch['source']);output=Path(launch['output']);stdout=Path(launch['stdout'])
    if sha(source)!=launch['source_sha256']or source.read_text()!=script(launch['modules'],marker_output=output):
        raise ValueError('parallel worker script changed')
    if output.exists():
        with output.open('rb')as f:os.fsync(f.fileno())
    checked,incomplete=completed(output.read_text()if output.exists()else'',launch['modules'])
    if error is None and checked!=launch['modules']:raise ValueError('stock replay omitted requested module')
    record=dict(launch,checked=checked,incomplete=incomplete,error=error,receipt=receipt,
                output_sha256=sha(output)if output.exists()else None,
                stdout_sha256=sha(stdout)if stdout.exists()else None,script_format='v2-sidecar-markers')
    path=Path(launch['checkpoint']);atomic(path,record)
    with db:
        for m in checked:
            digest=launch['module_sha256'][m]
            prior=db.execute('SELECT sha FROM checked WHERE module=?',(m,)).fetchone()
            if prior and prior[0]!=digest:raise ValueError('conflicting replay checkpoint')
            db.execute('INSERT OR IGNORE INTO checked VALUES (?,?,?)',(m,digest,str(path)))
    return checked


def run(args):
    guard=active()
    if guard is None:raise ValueError('guarded external volume required')
    guard.check(args.out,need=128*1024**2);guard.check(args.project)
    project=args.project.resolve();out=args.out.absolute()
    if project==out or project in out.parents or out in project.parents:raise ValueError('replay evidence overlaps project')
    out.mkdir(exist_ok=True,parents=True)
    persistent=getattr(args,'persistent',False)
    seconds=366*86400 if persistent else int(datetime.datetime.fromisoformat(args.until_utc.replace('Z','+00:00')).timestamp()-time.time())
    if not persistent and not 60<seconds<=28800:raise ValueError('explicit remaining block must be 61 seconds to eight hours')
    runner=ArchiveRunner(out,seconds);runner.rss_limit_kib=32*1024**2
    signal.signal(signal.SIGTERM,runner.stop);signal.signal(signal.SIGINT,runner.stop)
    # This lock lasts through workers=0, unlike the heavy admission lock. Two
    # coordinators must never recover/commit the same baseline journal at once.
    lifetime=(args.baseline_run/'checkpoints/kernel/coordinator.lock').open('a')
    fcntl.flock(lifetime,fcntl.LOCK_EX|fcntl.LOCK_NB)
    shared=getattr(args,'scheduler_lock_fd',None)
    from .archive_scheduler import heavy_lock
    lock,shared=heavy_lock(shared)
    held=False
    def acquire():
        nonlocal held
        if not held:
            if not shared:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            held=True
    def release():
        nonlocal held
        if held:
            if not shared:fcntl.flock(lock,fcntl.LOCK_UN)
            held=False
    acquire();configure(project,args.toolchain);require_pin(project,args.toolchain,runner)
    if sha(args.toolchain/'src/lean/LeanChecker.lean')!=STOCK_SHA:raise ValueError('stock checker source differs')
    measurement=args.baseline_run/'checkpoints/measurement';copy=args.baseline_run/'checkpoints/native-copy'
    owner=args.baseline_run/'checkpoints/proof-cone/module-cone.json'
    required=set(json.loads(owner.read_text())['used_root_modules']);order=[m for m in topological(measurement)if m in required]
    if len(order)!=len(required):raise ValueError('owner cone missing from module graph')
    identity=dict(project=str(project),checker_source_sha256=STOCK_SHA,compiler_sha256=sha(args.toolchain/'bin/lean'),
                  copy_manifest_sha256=sha(copy/'copy-manifest.sha256'),module_closure_sha256=sha(measurement/'module-closure.json'))
    old=args.baseline_run/'checkpoints/kernel/identity.json'
    if json.loads(old.read_text())!=identity:raise ValueError('baseline replay identity differs')
    bound=dict(identity,owner_cone_sha256=sha(owner),coverage_policy='proof-owner-cone-plus-rebuilt-v1',coordinator_sha256=sha(Path(__file__)))
    if(out/'identity.json').exists()and json.loads((out/'identity.json').read_text())!=bound:raise ValueError('parallel runtime identity changed')
    atomic(out/'identity.json',bound)
    db=connect(args.baseline_run/'checkpoints/kernel/kernel.sqlite3')
    reference=sqlite3.connect('file:'+str(copy/'copy.sqlite3')+'?mode=ro',uri=True)
    def fingerprint(m):
        rel='.lake/build/lib/lean/'+m.replace('.','/')+'.olean';expected=reference.execute('SELECT sha FROM files WHERE path=?',(rel,)).fetchone()
        if expected is None or sha(project/rel)!=expected[0]:raise ValueError('compiled replay input differs: '+m)
        for suffix in ['.server','.private']:
            if Path(str(project/rel)+suffix).exists():raise ValueError('unexpected compiled part: '+m)
        return expected[0]
    # Recover only a stopped worker's independently completed stock prefix.
    for path in out.glob('*.launch.json'):
        launch=json.loads(path.read_text())
        if Path(launch['checkpoint']).exists():continue
        pid=launch.get('pid')
        if pid:
            actual=subprocess.run(['/bin/ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
            if launch['source']in actual:raise ValueError('previous replay worker still active; inspect before resume')
        if any(fingerprint(m)!=d for m,d in launch['module_sha256'].items()):raise ValueError('recovery inputs changed')
        commit_prefix(launch,'recovered stopped coordinator prefix',None,db)
    done=set()
    for i,(m,d,receipt) in enumerate(db.execute('SELECT module,sha,receipt FROM checked')):
        if i%128==0:runner.check(out)
        if m not in required:continue
        if fingerprint(m)!=d or not valid_replay(Path(receipt),m,d):raise ValueError('prior replay evidence differs: '+m)
        done.add(m)
    initial=len(done);pending=deque(m for m in order if m not in done)
    workers=[];events=[];peak_workers=0;began=time.monotonic();last=began;active_seconds=0.;worker_seconds=0.;last_progress=0.;last_upgrade=0.;backoff=4;reason=None;fatal=None
    def launch_worker():
        nonlocal peak_workers
        chunk_size=int(control.get('chunk_size',args.chunk_size))
        if not 1<=chunk_size<=args.chunk_size:raise ValueError('control chunk size must fit the configured maximum')
        modules=[pending.popleft()for _ in range(min(chunk_size,len(pending)))];prefix=out/(str(time.time_ns())+'-kernel')
        source=prefix.with_suffix('.lean');output=prefix.with_suffix('.markers');stdout=prefix.with_suffix('.stdout');checkpoint=prefix.with_suffix('.checkpoint.json')
        digests={m:fingerprint(m)for m in modules};source.write_text(script(modules,marker_output=output))
        with source.open('rb')as f:os.fsync(f.fileno())
        launch=dict(modules=modules,module_sha256=digests,source=str(source),source_sha256=sha(source),output=str(output),stdout=str(stdout),checkpoint=str(checkpoint),stock_checker_source_sha256=STOCK_SHA)
        journal=prefix.with_suffix('.launch.json');atomic(journal,launch)
        stream=stdout.open('xb');process=subprocess.Popen([str(args.toolchain/'bin/lean'),'--tstack=400000','-DElab.async=false',str(source)],cwd=project,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        launch['pid']=process.pid;atomic(journal,launch)
        workers.append(dict(process=process,stream=stream,launch=launch,began=time.monotonic(),peak=0,error=None,term_at=None))
        peak_workers=max(peak_workers,len(workers))
    def terminate(w,why):
        if w['term_at']is None:
            w['error']=why;w['term_at']=time.monotonic()
            try:os.killpg(w['process'].pid,signal.SIGTERM)
            except ProcessLookupError:pass
    def harvest(w):
        p=w['process'];w['stream'].flush();os.fsync(w['stream'].fileno());w['stream'].close()
        error=w['error']or(None if p.returncode==0 else 'compiler exit '+str(p.returncode))
        receipt=dict(exit_code=p.returncode,wall_seconds=time.monotonic()-w['began'],peak_rss_bytes=w['peak']*1024,stopped=w['error'])
        checked=commit_prefix(w['launch'],error,receipt,db);done.update(checked)
        if error and not w['error']:raise ValueError('unexpected replay failure: '+str(w['launch']['checkpoint']))
        missing=[m for m in w['launch']['modules']if m not in checked]
        if w['error']in ('aggregate RSS throttle','scheduler worker reduction'):pending.extendleft(reversed(missing))
        elif w['error']=='chunk time budget exhausted':raise BudgetExceeded('chunk time budget exhausted; prefix retained')
    def progress(status,requested):
        nonlocal last_progress
        rate=active_seconds/(len(done)-initial)if len(done)>initial else None
        result=dict(status=status,required_modules=len(required),checked_modules=len(done),remaining_modules=len(required)-len(done),baseline_total_checked=db.execute('SELECT COUNT(*) FROM checked').fetchone()[0],
            coverage_policy='proof-owner-cone-plus-rebuilt-v1',new_modules=len(done)-initial,active_wall_seconds=active_seconds,invocation_wall_seconds=time.monotonic()-began,
            seconds_per_module=rate,projected_remaining_seconds=rate*(len(required)-len(done))if rate else None,
            active_workers=len(workers),peak_workers=peak_workers,requested_workers=requested,effective_worker_limit=backoff,
            worker_seconds=worker_seconds,worker_seconds_per_module=worker_seconds/(len(done)-initial)if len(done)>initial else None,
            peak_rss_bytes=runner.peak*1024,minimum_internal_free=guard.minimum_internal_free,minimum_external_free=runner.minimum_free_bytes,error=reason,
            active=[dict(pid=w['process'].pid,modules=w['launch']['modules'],source=w['launch']['source'])for w in workers],events=events,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        atomic(out/'progress.json',result);last_progress=time.monotonic();return result
    requested=args.workers
    try:
        while True:
            now=time.monotonic();active_seconds+=(now-last)if workers else 0;worker_seconds+=(now-last)*len(workers);last=now
            control=json.loads(args.control.read_text())if args.control and args.control.exists()else{}
            requested=int(control.get('workers',args.workers))
            if not 0<=requested<=4:raise ValueError('control workers must be 0..4')
            for w in list(workers):
                w['peak']=max(w['peak'],process_tree_rss(w['process'].pid))
                if w['process'].poll()is not None:harvest(w);workers.remove(w);continue
                if now-w['began']>args.chunk_seconds:terminate(w,'chunk time budget exhausted')
                if w['term_at']and now-w['term_at']>30:
                    try:os.killpg(w['process'].pid,signal.SIGKILL)
                    except ProcessLookupError:pass
            resident=process_tree_rss(os.getpid());runner.peak=max(runner.peak,resident)
            if resident*1024>30*GIB and workers and workers[-1]['term_at']is None:
                backoff=memory_backoff(len(workers),resident*1024);terminate(workers[-1],'aggregate RSS throttle')
                events.append(dict(kind='rss-throttle',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),rss_bytes=resident*1024,new_worker_limit=backoff))
            runner.check(out)
            allowed=min(backoff,worker_admission(requested,args.worker_reserve_gib*GIB,max(512*1024**2,(resident-sum(w['peak']for w in workers))*1024)))
            # A user becoming active reduces the *running* count as well as
            # admission. Completed stock prefixes survive the interruption.
            if getattr(args,'strict_workers',False):
                live=[w for w in workers if w['term_at']is None]
                for w in reversed(live[allowed:]):terminate(w,'scheduler worker reduction')
            if requested==0 and not workers:release()
            if allowed and pending:
                if not held:
                    try:acquire()
                    except BlockingIOError:allowed=0
                while len(workers)<allowed and pending:runner.check(out);launch_worker()
            publications=list(dict.fromkeys(args.publication+[Path(p)for p in control.get('publications',[])]))
            if publications and(held or shared)and (now-last_upgrade>=60 or not pending and not workers):
                from .archive_tiers import upgrade_if_ready
                for publication in publications:upgrade_if_ready(publication,args.toolchain,runner,db)
                last_upgrade=time.monotonic()
            if not pending and not workers:progress('complete',requested);break
            if now-last_progress>5:progress('paused'if not workers and requested==0 else'draining'if requested==0 else'running',requested)
            time.sleep(.2)
    except BaseException as exc:
        reason=str(exc);fatal=exc
    finally:
        for w in workers:terminate(w,reason or'coordinator stop')
        until=time.monotonic()+35
        while workers:
            for w in list(workers):
                if w['process'].poll()is not None:
                    try:harvest(w)
                    except BaseException as exc:reason=reason or str(exc)
                    workers.remove(w)
                elif time.monotonic()>until:
                    try:os.killpg(w['process'].pid,signal.SIGKILL)
                    except ProcessLookupError:pass
            time.sleep(.05)
        result=progress('stopped'if reason else'complete',requested);release();lock.close();db.close();reference.close();lifetime.close()
    if fatal and not isinstance(fatal,BudgetExceeded):raise fatal
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['project','baseline-run','toolchain','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--until-utc');p.add_argument('--persistent',action='store_true');p.add_argument('--strict-workers',action='store_true')
    p.add_argument('--scheduler-lock-fd',type=int);p.add_argument('--control',type=Path);p.add_argument('--publication',type=Path,action='append',default=[])
    p.add_argument('--workers',type=int,default=3);p.add_argument('--worker-reserve-gib',type=float,default=9)
    p.add_argument('--chunk-size',type=int,default=16);p.add_argument('--chunk-seconds',type=int,default=1200)
    a=p.parse_args(argv)
    if not a.persistent and not a.until_utc:p.error('--until-utc or --persistent required')
    if not 1<=a.chunk_size<=256 or not 1<=a.workers<=4:p.error('invalid worker/chunk count')
    print(json.dumps(run(a)),flush=True)


if __name__=='__main__':main()
