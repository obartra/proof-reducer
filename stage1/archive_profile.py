"""Read-only, checkpointed replay timings and auditable shared-import experiments."""
from collections import defaultdict
import json
from pathlib import Path
import sqlite3
import time

from .archive_cut import configure,require_pin
from .archive_kernel import STOCK_SHA
from .archive_modules import topological
from .runtime import atomic,sha,BudgetExceeded,CommandFailed


def plan_experiments(baseline,context_counts,out):
    db=sqlite3.connect('file:'+str(baseline/'checkpoints/measurement/imports.sqlite3')+'?mode=ro',uri=True)
    graph={m:json.loads(deps)for m,deps in db.execute('SELECT name,imports FROM modules')};db.close()
    cone=set(json.loads((baseline/'checkpoints/proof-cone/module-cone.json').read_text())['used_root_modules'])
    degree={}
    for m in topological(graph):degree[m]=1+max((degree[d]for d in graph[m]if d in degree),default=0)
    by_imports=defaultdict(list)
    for m in sorted(cone):
        if context_counts[m]<=40000:by_imports[tuple(graph[m])].append(m)
    groups=sorted((v for v in by_imports.values()if len(v)>=5),key=lambda v:(degree[v[0]],context_counts[v[0]],v[0]))
    if len(groups)<5:raise ValueError('fewer than five comparable shared-import cohorts')
    selected=[groups[round((len(groups)-1)*q/4)][:5]for q in range(5)]
    experiments=[]
    for i,group in enumerate(selected):
        experiments.append(dict(id=f'stock-{i}',mode='stock',modules=group,seconds=1800))
        experiments.extend(dict(id=f'lifetime-{i}-{j}',mode='lifetime',modules=[m],seconds=900)for j,m in enumerate(group))
        experiments.append(dict(id=f'shared-{i}',mode='shared',modules=group,seconds=1800))
    # Deep points are budget-censored diagnostics, not assumed successful work.
    for i,threshold in enumerate([80000,150000]):
        candidates=sorted((m for m in cone if context_counts[m]>=threshold),key=lambda m:(context_counts[m],m))
        if candidates:experiments.append(dict(id=f'deep-{i}',mode='stock',modules=[candidates[0]],seconds=300,diagnostic=True))
    result=dict(experiments=experiments,rebuild_modules=sorted({m for x in experiments for m in x['modules']}),
                topological_rebuild=[],groups=[dict(modules=g,import_depth=degree[g[0]],closure_modules=context_counts[g[0]])for g in selected],
                eligible_shared_groups=len(groups),eligible_shared_modules=sum(len(g)for g in groups),
                sample_policy='five import-depth quantiles of equal-import groups with context<=40000, five modules each; two deep censored points',
                baseline_manifest_sha256=sha(baseline/'checkpoints/native-copy/copy-manifest.sha256'))
    atomic(out,result);return result


def parse_trace(path,modules,complete=True):
    rows=[json.loads(line)for line in path.read_text().splitlines()]if path.exists()else[]
    expected=list(modules);finished=[r['module']for r in rows if r['event']=='complete']
    if complete and finished!=expected:raise ValueError('profile omitted or reordered a module')
    for module in finished:
        events=[r['event']for r in rows if r['module']==module]
        if events!=['begin','module-data','imports','declarations','checked','complete']:
            raise ValueError('profile proof/phase evidence missing: '+module)
        declarations=next(r['rows']for r in rows if r['module']==module and r['event']=='declarations')
        if len({r['name']for r in declarations})!=len(declarations):raise ValueError('duplicate declaration evidence')
    return rows


def run_step(project,toolchain,evidence,plan,runner,cfg):
    progress=evidence/'profile-progress.json';done=json.loads(progress.read_text())['done']if progress.exists()else{}
    step=next(x for x in plan['experiments']if x['id']not in done)
    out=evidence/step['id'];out.mkdir(exist_ok=True)
    helper=Path(__file__).with_name('ReplayProfile.lean')
    request=out/'request.json';trace=out/'trace.jsonl'
    if trace.exists():
        # Preserve every incomplete diagnostic rather than overwriting evidence.
        out=evidence/(step['id']+'-resume-'+str(time.time_ns()));out.mkdir();request=out/'request.json';trace=out/'trace.jsonl'
    configure(project,toolchain);require_pin(project,toolchain,runner)
    if sha(toolchain/'src/lean/LeanChecker.lean')!=STOCK_SHA:raise ValueError('stock checker identity differs')
    reference=sqlite3.connect('file:'+str(Path(cfg['baseline_run'])/'checkpoints/native-copy/copy.sqlite3')+'?mode=ro',uri=True)
    fingerprints={}
    for module in step['modules']:
        rel='.lake/build/lib/lean/'+module.replace('.','/')+'.olean'
        expected=reference.execute('SELECT sha FROM files WHERE path=?',(rel,)).fetchone()
        if not expected or sha(project/rel)!=expected[0]:raise ValueError('profile compiled input differs: '+module)
        fingerprints[module]=expected[0]
    reference.close();atomic(request,dict(modules=step['modules'],mode=step['mode']))
    failure=None;receipt=None;began=time.monotonic()
    try:
        with runner.phase('replay experiment '+step['id'],step['seconds']):
            receipt=runner.run('replay-profile',[str(toolchain/'bin/lean'),'--tstack=400000','--run',str(helper),str(request),str(trace)],project,output=out/'stdout.log')
    except(BudgetExceeded,CommandFailed)as exc:failure=exc
    rows=parse_trace(trace,step['modules'],complete=failure is None)
    result=dict(step=step,complete=failure is None,error=str(failure)if failure else None,receipt=receipt,
                wall_seconds=time.monotonic()-began,peak_rss_bytes=runner.peak*1024,
                module_sha256=fingerprints,helper=str(helper),helper_sha256=sha(helper),
                stock_checker_source_sha256=STOCK_SHA,kernel_replay_source_sha256=sha(toolchain/'src/lean/Lean/Replay.lean'),
                request=str(request),request_sha256=sha(request),trace=str(trace),trace_sha256=sha(trace)if trace.exists()else None,
                timings=[r for r in rows if r['event']!='declarations'],declarations=sum(len(r['rows'])for r in rows if r['event']=='declarations'))
    atomic(out/'result.json',result)
    # A slow experiment is a censored observation, not an endlessly retried
    # service failure. Resource stops still resume, and kernel failures never
    # become harmless diagnostic timeouts.
    timed_out=isinstance(failure,BudgetExceeded)and str(failure)==('replay experiment '+step['id']+' time budget exhausted')
    if failure and not timed_out:raise failure
    done[step['id']]=dict(path=str(out/'result.json'),sha256=sha(out/'result.json'),complete=result['complete'])
    atomic(progress,dict(done=done,total=len(plan['experiments']),complete=len(done)==len(plan['experiments'])))
    return result


def compare_results(plan,progress):
    done=progress.get('done',{});results={k:json.loads(Path(v['path']).read_text())for k,v in done.items()}
    modes={mode:[]for mode in ['stock','shared','lifetime']};names={mode:{}for mode in modes}
    for key,result in results.items():
        step=result['step']
        if step.get('diagnostic')or not result['complete']:continue
        modes[step['mode']].append(result)
        for row in parse_trace(Path(result['trace']),step['modules']):
            if row['event']=='declarations':names[step['mode']][row['module']]=row['rows']
    expected={m for g in plan['groups']for m in g['modules']}
    comparable=all(set(names[mode])==expected for mode in names)
    agreement=comparable and all(names['stock'][m]==names['shared'][m]==names['lifetime'][m]for m in expected)
    totals={mode:dict(modules=sum(len(r['step']['modules'])for r in rows),wall_seconds=sum(r['wall_seconds']for r in rows),peak_rss_bytes=max([r['peak_rss_bytes']for r in rows]or[0]))for mode,rows in modes.items()}
    speedup=totals['stock']['wall_seconds']/totals['shared']['wall_seconds']if comparable and totals['shared']['wall_seconds']else None
    return dict(complete=comparable,per_declaration_agreement=agreement,speedup_shared=speedup,
                switch_admitted=bool(agreement and speedup>=3 and totals['shared']['peak_rss_bytes']<30*1024**3),totals=totals)
