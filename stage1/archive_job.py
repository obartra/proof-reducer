"""One resumable archive service transaction; no block-end finalization gap."""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import signal
import time
import traceback

from .archive_cut import build,emit,source_check,audit_helper,configure,require_pin
from .archive_inventory import prepare,check
from .archive_rebuilt import replay_chunks
from .archive_kernel import ArchiveRunner
from .archive_tiers import publish
from .archive_scheduler import heavy_lock,failure_window
from .adapter import AXIOMS
from .archive import TARGETS
from .runtime import atomic,sha,BudgetExceeded,CommandFailed
from .volume_guard import active,VolumeUnavailable

def load(path):return json.loads(Path(path).read_text())

def replay_step_budget(cfg):
    seconds=cfg.get('replay_step_seconds',10800)
    if not isinstance(seconds,int)or isinstance(seconds,bool)or not 10800<=seconds<=39600:
        raise ValueError('replay step budget must be 3 to 11 hours inside the 12-hour transaction')
    return seconds

def source_reference_admitted(cfg):
    path=cfg.get('source_reference_gate')
    if not path:return True
    if not Path(path).is_file():return False
    gate=load(path)
    return gate.get('passed')is True and gate.get('plan_sha256')==sha(Path(cfg['records'])/'plan.json')

def next_transaction(cfg):
    e=Path(cfg['records']);plan=load(e/'plan.json')
    state=load(e/'service-state.json')if(e/'service-state.json').exists()else{}
    if state.get('phase')in ('failed','published','aborted-canary','paused-time-admission'):return state['phase'],None
    if cfg.get('kind')=='replay-profile':
        done=load(e/'profile-progress.json').get('done',{})if(e/'profile-progress.json').exists()else{}
        pending=[x for x in plan['experiments']if x['id']not in done]
        return ('profile',pending[0]['modules'][0])if pending else('published',None)
    if not(e/'emission.json').exists():return 'emit',None
    if not(e/'inventory-plan.json').exists():return 'prepare',None
    built=load(e/'build-progress.json').get('modules',{})if(e/'build-progress.json').exists()else{}
    pending=[m for m in plan['topological_rebuild']if m not in built]
    if pending:return 'build',pending[0]
    for phase,path in [('source-check','service-source-check.json'),('inventory','compiled-inventory-audit.json'),('replay','rebuilt-replay.json'),('audit','target-gates.json')]:
        if not(e/path).exists():
            if phase=='replay':
                import sqlite3
                checked=set();dbpath=e/'rebuilt-replay.sqlite3'
                if dbpath.exists():
                    db=sqlite3.connect('file:'+str(dbpath)+'?mode=ro',uri=True);checked={r[0]for r in db.execute('SELECT module FROM checked')};db.close()
                return phase,next((m for m in plan['topological_rebuild']if m not in checked),None)
            return phase,None
    return ('publish'if source_reference_admitted(cfg)else'awaiting-source-references'),None

def audit_one(project,baseline,toolchain,evidence,runner,cfg):
    helper,digest=audit_helper(evidence,runner)
    partial=evidence/'service-target-audits.json';results=load(partial)if partial.exists()else{}
    if not results and cfg.get('reuse_baseline_audit'):
        original=load(cfg['reuse_baseline_audit'])
        if original['helper_source_sha256']!=digest:raise ValueError('baseline audit helper differs')
        row=original['results']['baseline'];raw=Path(row['receipt']['argv'][-1])
        if row['receipt']['exit_code']or row['receipt'].get('stopped')or sha(raw)!=row['sha256']:raise ValueError('reused baseline audit receipt differs')
        if {r['name']:r for r in load(raw)['targets']}!=row['targets']:raise ValueError('reused baseline audit payload differs')
        # Bind immutable baseline identity, rather than accepting an audit from
        # an arbitrary project that happens to have the same target names.
        publication=load(Path(cfg['reuse_baseline_audit']).parent/'PUBLISHED.json')
        prior=load(Path(publication['publication'])/'result.json')
        if Path(prior['baseline_run']).resolve()!=Path(cfg['baseline_run']).resolve():raise ValueError('baseline audit belongs to another baseline')
        if prior['component_hashes']['target-gates.json']!=sha(Path(cfg['reuse_baseline_audit'])):raise ValueError('published baseline audit binding differs')
        results['baseline']=row
        atomic(evidence/'baseline-audit-reuse.json',dict(source=cfg['reuse_baseline_audit'],sha256=sha(Path(cfg['reuse_baseline_audit'])),baseline_identity_sha256=sha(Path(cfg['baseline_run'])/'checkpoints/kernel/identity.json')))
    for label,workspace in [('baseline',baseline),('candidate',project)]:
        if label in results:
            row=results[label]
            if sha(Path(row['receipt']['argv'][-1]))!=row['sha256']:raise ValueError('target audit partial changed')
            continue
        configure(workspace,toolchain);require_pin(workspace,toolchain,runner)
        stamp=str(time.time_ns())+'-'+label;request=evidence/(stamp+'-audit-request.json');output=evidence/(stamp+'-audit.json')
        atomic(request,dict(modules=['Main'],targets=TARGETS,walk=False))
        runner.admit(label+'-target-audit',workspace,16*1024**2,basis='five target statements/axioms, immutable compiled inputs')
        with runner.phase(label+' target audit',10800):receipt=runner.run(label+'-target-audit',[str(toolchain/'bin/lean'),'--tstack=400000','--run',str(helper),'analyze',str(request),str(output)],workspace)
        rows={r['name']:r for r in load(output)['targets']}
        if set(rows)!=set(TARGETS)or any(set(r['axioms'])-AXIOMS for r in rows.values()):raise ValueError('missing target or forbidden axiom')
        results[label]=dict(targets=rows,receipt=receipt,sha256=sha(output));atomic(partial,results)
        break
    if set(results)!={'baseline','candidate'}:return None
    if any((results['baseline']['targets'][n]['type'],results['baseline']['targets'][n]['module'])!=(results['candidate']['targets'][n]['type'],results['candidate']['targets'][n]['module'])for n in TARGETS):raise ValueError('exact elaborated target statement or owner changed')
    result=dict(axiom_audit='pass',exact_statement_diff='pass',results=results,helper_source_sha256=digest,helper=str(helper),import_memory_policy='process lifetime',full_gate_passed=False)
    atomic(evidence/'target-gates.json',result);return result

def remaining_admission(cfg,state,built,now,kernel_checked=None):
    expected=cfg.get('module_source_estimates',{})
    if not expected:return None
    measured=sum(row['receipt']['wall_seconds']for row in built.values());planned=sum(expected[m]for m in built)
    factor=max(1.,measured/planned)if planned else 1.
    elapsed=max(0.,now-state['first_service_start_time'])
    source_left=max(0.,cfg['source_seconds_estimate']-planned)*factor
    # Never reduce the frozen kernel estimate based on a fast source canary.
    kernel_checked=kernel_checked or{};kernel_expected=cfg.get('module_kernel_estimates',{})
    kernel_planned=sum(kernel_expected.get(m,0.)for m in kernel_checked);kernel_measured=sum(kernel_checked.values())
    kernel_factor=max(1.,kernel_measured/kernel_planned)if kernel_planned else 1.
    kernel_left=max(0.,cfg['kernel_seconds_estimate']-kernel_planned)*kernel_factor
    projected=elapsed+source_left+kernel_left+cfg.get('finalization_seconds',4600)
    return dict(admitted=projected<cfg.get('admission_max_seconds',10*86400),projected_total_seconds=projected,source_cost_factor=factor,source_measured_seconds=measured,source_planned_seconds=planned,elapsed_seconds=elapsed,source_remaining_seconds=source_left,kernel_reserve_seconds=kernel_left,kernel_cost_factor=kernel_factor,kernel_measured_seconds=kernel_measured)

def run(cfg,fd):
    e=Path(cfg['records']);project=Path(cfg['workspace']);base=Path(cfg['baseline_run']);baseline=base/'baseline-cache';toolchain=Path(cfg['toolchain'])
    guard=active()
    if guard is None:raise ValueError('guarded external service required')
    guard.check(e,need=128*1024**2)
    lock,shared=heavy_lock(fd)
    if not shared:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    lifetime=(e/'service-transaction.lock').open('a');fcntl.flock(lifetime,fcntl.LOCK_EX|fcntl.LOCK_NB)
    r=ArchiveRunner(e,12*3600);r.rss_limit_kib=29*1024**2
    signal.signal(signal.SIGTERM,r.stop);signal.signal(signal.SIGINT,r.stop)
    plan=load(e/'plan.json');phase,module=next_transaction(cfg);began=time.monotonic()
    before=load(e/'service-state.json')if(e/'service-state.json').exists()else{}
    state=dict(before,phase=phase,module=module,started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    state.setdefault('first_service_start_time',time.time())
    atomic(e/'service-state.json',state)
    try:
        if cfg.get('admission_max_seconds')and time.time()-state['first_service_start_time']>=cfg['admission_max_seconds']:
            state['phase']='paused-time-admission';state['pause_reason']='ten-day admitted service horizon exhausted';return state
        if phase=='emit':emit(baseline,project,base,e,plan,r)
        elif phase=='prepare':prepare(baseline,e,plan,r)
        elif phase=='build':
            if cfg.get('build_control'):
                from .archive_build_pool import run as build_pool
                build_pool(project,toolchain,e,plan,r,cfg,state)
            else:
                one=dict(plan,topological_rebuild=[module]);build(project,toolchain,e,one,r,10800)
            if cfg.get('canary')and not cfg.get('build_control'):
                attempts=list(state.get('build_attempts',[]));attempts.append(True);state['build_attempts']=attempts
                window=failure_window(attempts,len(plan['topological_rebuild']));state['failure_window']=window
                if len(attempts)==window['canary_modules']:
                    atomic(e/'canary-result.json',dict(passed=True,**window,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
            if cfg.get('canary'):
                admission=remaining_admission(cfg,state,load(e/'build-progress.json')['modules'],time.time())
                if admission:
                    state['time_admission']=admission
                    if not admission['admitted']:
                        state['phase']='paused-time-admission'
                        atomic(e/(str(time.time_ns())+'-time-admission-stop.json'),admission)
        elif phase=='profile':
            from .archive_profile import run_step
            run_step(project,toolchain,e,plan,r,cfg)
        elif phase=='source-check':atomic(e/'service-source-check.json',source_check(project,e,plan,r))
        elif phase=='inventory':check(project,baseline,base,e,plan,toolchain,r)
        elif phase=='replay':
            replay_chunks(project,toolchain,e,plan,r,chunk_size=1,max_chunks=1,step_seconds=replay_step_budget(cfg))
            if cfg.get('canary')and cfg.get('module_kernel_estimates'):
                import sqlite3
                db=sqlite3.connect('file:'+str(e/'rebuilt-replay.sqlite3')+'?mode=ro',uri=True);checked={}
                for m,_,path in db.execute('SELECT * FROM checked'):
                    receipt=load(path).get('receipt')or{}
                    checked[m]=receipt.get('wall_seconds',cfg['module_kernel_estimates'][m])
                db.close();admission=remaining_admission(cfg,state,load(e/'build-progress.json')['modules'],time.time(),checked);state['time_admission']=admission
                if not admission['admitted']:state['phase']='paused-time-admission';atomic(e/(str(time.time_ns())+'-time-admission-stop.json'),admission)
        elif phase=='audit':
            built=load(e/'build-progress.json');binding=dict(plan_sha256=sha(e/'plan.json'),outputs={m:b['outputs']for m,b in built['modules'].items()})
            if(e/'audit-inputs.json').exists()and load(e/'audit-inputs.json')!=binding:raise ValueError('audit compiled inputs changed')
            atomic(e/'audit-inputs.json',binding);audit_one(project,baseline,toolchain,e,r,cfg)
        elif phase=='publish':
            if not source_reference_admitted(cfg):raise ValueError('source-reference gate missing, unsafe or bound to another plan')
            if cfg.get('source_reference_gate'):
                atomic(e/'source-reference-admission.json',dict(path=cfg['source_reference_gate'],sha256=sha(Path(cfg['source_reference_gate'])),gate=load(cfg['source_reference_gate'])))
            out=Path(cfg['publication']);result=publish(project,e,base,out,toolchain,r)
            atomic(e/'PUBLISHED.json',dict(published=True,tier=result['tier'],publication=str(out),workspace=str(project),protect_workspace=True))
            alias=Path(cfg['current_alias'])
            if alias.exists()and not alias.is_symlink():raise ValueError('current alias is not a link')
            if alias.is_symlink()and not(alias.resolve()/'result.json').is_file():raise ValueError('current alias is not a publication')
            pending=alias.with_name(alias.name+'.pending');pending.symlink_to(os.path.relpath(out,alias.parent),target_is_directory=True);pending.replace(alias)
            state['phase']='published';state['tier']=result['tier']
        elif phase not in ('published','failed','aborted-canary','paused-time-admission'):raise ValueError('unknown service phase')
        state['last_completed_transaction']=dict(phase=phase,module=module,wall_seconds=time.monotonic()-began)
        state.pop('error',None)
        state.pop('resource_pause',None);state.pop('pause_reason',None)
    except (BudgetExceeded,VolumeUnavailable)as exc:
        state['pause_reason']=str(exc);state['resource_pause']=True
        raise
    except BaseException as exc:
        if isinstance(exc,CommandFailed)and cfg.get('canary')and phase=='build':
            attempts=list(state.get('build_attempts',[]))
            if not cfg.get('build_control'):attempts.append(False)
            state['build_attempts']=attempts
            window=failure_window(attempts,len(plan['topological_rebuild']));state['failure_window']=window
            state['phase']='aborted-canary'if window['abort']else'failed'
        else:state['phase']='failed'
        state['error']=str(exc);state['failed_phase']=phase
        atomic(e/(str(time.time_ns())+'-service-failure.json'),dict(error=str(exc),phase=phase,module=module,traceback=traceback.format_exc(),no_bisection=bool(cfg.get('canary'))))
        raise
    finally:
        state.update(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),peak_rss_bytes=max(state.get('peak_rss_bytes',0),r.peak*1024),minimum_internal_free=min(state.get('minimum_internal_free',10**30),guard.minimum_internal_free or 10**30),minimum_external_free=min(state.get('minimum_external_free',10**30),r.minimum_free_bytes))
        try:atomic(e/'service-state.json',state)
        finally:
            if not shared:fcntl.flock(lock,fcntl.LOCK_UN)
            lock.close();lifetime.close()
    return state

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--scheduler-lock-fd',type=int,required=True);a=p.parse_args()
    try:run(load(a.config),a.scheduler_lock_fd)
    except (BudgetExceeded,VolumeUnavailable):raise SystemExit(75)

if __name__=='__main__':main()
