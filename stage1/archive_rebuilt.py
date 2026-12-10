"""Resumable rebuilt-module stock replay, with bounded independent chunks."""
import json
from pathlib import Path
import sqlite3
import time
from .archive import connect
from .archive_cut import configure,require_pin,valid_replay
from .archive_kernel import STOCK_SHA,script
from .archive_parallel import commit_prefix
from .runtime import atomic,sha,BudgetExceeded,CommandFailed


def replay_chunks(project,toolchain,evidence,plan,runner,chunk_size=8,max_chunks=None,step_seconds=None):
    configure(project,toolchain);require_pin(project,toolchain,runner)
    if sha(toolchain/'src/lean/LeanChecker.lean')!=STOCK_SHA:raise ValueError('stock checker pin changed')
    modules=plan['topological_rebuild']
    if len(set(modules))!=len(modules)or set(modules)!=set(plan['rebuild_modules']):raise ValueError('invalid rebuilt module order')
    digests={m:sha((project/'.lake/build/lib/lean'/Path(*m.split('.'))).with_suffix('.olean'))for m in modules}
    db=connect(evidence/'rebuilt-replay.sqlite3');db.execute('CREATE TABLE IF NOT EXISTS checked(module TEXT PRIMARY KEY,sha TEXT,receipt TEXT)')
    # A reboot/unmount may prevent the last completed prefix from reaching the
    # database. The launch journal and exact stock markers are authoritative.
    for journal in evidence.glob('*-rebuilt-kernel.launch.json'):
        launch=json.loads(journal.read_text());checkpoint=Path(launch['checkpoint'])
        if checkpoint.exists():continue
        if any(digests.get(m)!=d for m,d in launch['module_sha256'].items()):raise ValueError('recovered rebuilt inputs differ')
        commit_prefix(launch,'recovered interrupted service prefix',None,db)
    done={}
    for m,d,r in db.execute('SELECT * FROM checked'):
        if m not in digests or d!=digests[m]or not valid_replay(Path(r),m,d):raise ValueError('rebuilt replay checkpoint differs')
        done[m]=r
    heavy={'Main','Supplements.Kernels.MainTheoremsAll'}
    chunks_this_call=0
    try:
        while len(done)<len(modules):
            runner.check(project);pending=[m for m in modules if m not in done];batch=[]
            for m in pending:
                if batch and (m in heavy or len(batch)>=chunk_size):break
                batch.append(m)
                if m in heavy:break
            prefix=evidence/(str(time.time_ns())+'-rebuilt-kernel');source=prefix.with_suffix('.lean');output=prefix.with_suffix('.markers');stdout=prefix.with_suffix('.stdout');checkpoint=prefix.with_suffix('.checkpoint.json')
            source.write_text(script(batch,marker_output=output))
            launch=dict(modules=batch,module_sha256={m:digests[m]for m in batch},source=str(source),source_sha256=sha(source),output=str(output),stdout=str(stdout),checkpoint=str(checkpoint),stock_checker_source_sha256=STOCK_SHA)
            atomic(prefix.with_suffix('.launch.json'),launch);receipt=None;failure=None
            try:
                with runner.phase('rebuilt stock replay chunk',step_seconds or(3600 if batch[0]in heavy else 1200)):
                    receipt=runner.run('replay-rebuilt-chunk',[str(toolchain/'bin/lean'),'--tstack=400000','-DElab.async=false',str(source)],project,output=stdout)
            except(BudgetExceeded,CommandFailed)as e:failure=e
            checked=commit_prefix(launch,str(failure)if failure else None,receipt,db)
            done.update({m:str(checkpoint)for m in checked})
            atomic(evidence/'rebuilt-replay-progress.json',dict(checked_modules=len(done),required_modules=len(modules),complete=len(done)==len(modules),error=str(failure)if failure else None))
            if failure:raise failure
            chunks_this_call+=1
            if max_chunks and chunks_this_call>=max_chunks and len(done)<len(modules):return None
        paths=list(dict.fromkeys(done[m]for m in modules));chunks=[dict(path=p,sha256=sha(Path(p)))for p in paths]
        combined=[]
        for p in paths:combined.extend(json.loads(Path(p).read_text())['checked'])
        if combined!=modules:raise ValueError('rebuilt chunk order differs from exact plan')
        result=dict(complete=True,checked=modules,module_sha256=digests,chunks=chunks,
                    stock_checker_source_sha256=STOCK_SHA,script_format='v3-chunked-rebuilt-replay',full_gate_passed=False)
        atomic(evidence/'rebuilt-replay.json',result);return result
    finally:db.close()
