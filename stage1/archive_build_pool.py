"""Dependency-aware candidate compiler pool; one writer commits checkpoints."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import time

from .archive_cut import build
from .archive_kernel import ArchiveRunner
from .archive_scheduler import build_reserve,failure_window,GIB
from .runtime import atomic,CommandFailed,BudgetExceeded


def ready_modules(order,imports,built,running):
    pending=set(order)-set(built)
    return [m for m in order if m in pending and m not in running and not(set(imports[m])&pending)]


class WorkerRunner(ArchiveRunner):
    def __init__(self,evidence,parent,cancel):
        super().__init__(evidence,12*3600);self.parent=parent;self.cancel=cancel
        self.rss_limit_kib=29*1024**2
    def check(self,cwd):
        if self.parent.interrupted or self.cancel[0]:self.stop()
        self.parent.check(cwd)
        return super().check(cwd)


def run(project,toolchain,evidence,plan,parent,cfg,state):
    control=Path(cfg['build_control']);progress=evidence/'build-progress.json'
    built=json.loads(progress.read_text())['modules']if progress.exists()else{}
    attempts=list(state.get('build_attempts',[]));window=failure_window(attempts+[True],len(plan['rebuild_modules']))
    end=window['end'];order=plan['topological_rebuild'];pending_order=[m for m in order if m not in built][:max(0,end-len(attempts))]
    imports=plan['rewritten_imports']
    # Unedited affected modules retain their original direct imports.
    if any(m not in imports for m in pending_order):
        from .archive_cut import load_graph
        imports=dict(load_graph(Path(cfg['baseline_run'])),**imports)
    running={};cancel=[False];failure=None;children=[]
    def worker(module):
        child=evidence/'builders'/hashlib.sha256(module.encode()).hexdigest()[:20];child.mkdir(parents=True,exist_ok=True)
        runner=WorkerRunner(child,parent,cancel);children.append(runner)
        one=dict(plan,topological_rebuild=[module])
        try:
            result=build(project,toolchain,child,one,runner,10800)['modules'][module]
            result['receipt']['log']=str(child.relative_to(evidence)/result['receipt']['log'])
            return result
        except CommandFailed as exc:
            exc.receipt['log']=str(child.relative_to(evidence)/exc.receipt['log'])
            raise CommandFailed(exc.receipt)from exc
    with ThreadPoolExecutor(max_workers=3)as pool:
        while pending_order or running:
            parent.check(project)
            limits=json.loads(control.read_text());slots=max(0,min(3,int(limits['workers'])));budget=limits['memory_bytes']
            reserves={m:build_reserve(cfg,m)for m in running}
            candidates=ready_modules(pending_order,imports,built,running)
            for m in candidates:
                reserve=build_reserve(cfg,m)
                if len(running)>=slots or sum(reserves.values())+reserve>budget:break
                running[m]=pool.submit(worker,m);reserves[m]=reserve
            ready=[m for m,f in running.items()if f.done()]
            for m in ready:
                f=running.pop(m)
                try:
                    result=f.result();built[m]=result;attempts.append(True);pending_order.remove(m)
                    atomic(progress,dict(complete=len(built)==len(plan['rebuild_modules']),modules=built,source_rebuilds=len(built),full_gate_passed=False))
                except CommandFailed as exc:
                    attempts.append(False);failure=exc;cancel[0]=True
                except BaseException as exc:failure=exc;cancel[0]=True
                state['build_attempts']=attempts;state['failure_window']=failure_window(attempts,len(plan['rebuild_modules']))
                atomic(evidence/'build-pool-state.json',state)
                if failure:break
            waiting=next((m for m in pending_order if m not in built and m not in running),None)
            reserved=sum(build_reserve(cfg,m)for m in running)
            atomic(evidence/'build-pool-status.json',dict(active=list(running),workers=len(running),requested=slots,
                   reserve_bytes=reserved if running else build_reserve(cfg,waiting)if waiting else 0,
                   completed=len(built),total=len(plan['rebuild_modules']),window_end=end,waiting_module=waiting,
                   memory_budget_bytes=budget,blocked_reason='worker or memory admission'if pending_order and not running else None,observed=time.time()))
            if len(attempts)==max(1,__import__('math').ceil(len(plan['rebuild_modules'])*.02)) and not failure and not(evidence/'canary-result.json').exists():
                atomic(evidence/'canary-result.json',dict(passed=True,**state['failure_window'],timestamp=time.time()))
            if failure:
                # Completed workers keep their private receipts; the next run
                # never treats uncommitted outputs as successful checkpoints.
                for runner in children:runner.stop()
                break
            if not running and pending_order and not candidates:raise ValueError('candidate compiler dependency cycle or missing checkpoint')
            time.sleep(.5)
    parent.peak=max([parent.peak]+[r.peak for r in children])
    if failure:raise failure
    return state
