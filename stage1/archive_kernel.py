"""Resumable calls to the pinned, unmodified stock module replay function.

This is partial kernel evidence, never a four-part gate or a published result.
Direct calls were approved for the archive on 2026-11-26 (REPORT_A1.md).
"""
import argparse
import fcntl
import heapq
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import sys
import time

from .archive import connect
from .runtime import Runner, atomic, sha, BudgetExceeded, CommandFailed
from .volume_guard import active

STOCK_SHA='eb5dee411837629f09c5c18d63cc833d30335a46048bc586642742e90aa65d5f'
BEGIN='STAGE1_STOCK_REPLAY_BEGIN '
OK='STAGE1_STOCK_REPLAY_OK '


class ArchiveRunner(Runner):
    """Keep the block deadline across system sleep and forward clock changes."""
    def __init__(self, evidence, wall_seconds):
        self.utc_deadline=time.time()+wall_seconds
        super().__init__(evidence,wall_seconds)

    def check(self,cwd):
        if time.time()>=self.utc_deadline:
            raise BudgetExceeded('archive wall-clock deadline exhausted')
        return super().check(cwd)


def script(modules, *, marker_output=None):
    if not modules or any(not re.fullmatch(r"[\w'!?]+(?:\.[\w'!?]+)*",n)for n in modules):
        raise ValueError('invalid stock replay module list')
    names=', '.join(json.dumps(n,ensure_ascii=False)for n in modules)
    source=('import LeanChecker\n#eval do\n'
            f'  for module in (#[{names}] : Array String) do\n'
            f'    IO.println ("{BEGIN}" ++ module)\n'
            '    replayFromImports module.toName\n'
            f'    IO.println ("{OK}" ++ module)\n')
    if marker_output is None:return source
    # #eval redirects IO.getStdout into an in-memory message buffer. A real
    # file-backed sidecar is needed for interrupted-prefix durability.
    marker_literal=json.dumps(str(marker_output),ensure_ascii=False)
    return ('import LeanChecker\n#eval do\n'
            f'  let out := IO.FS.Stream.ofHandle (← IO.FS.Handle.mk {marker_literal} .write)\n'
            f'  for module in (#[{names}] : Array String) do\n'
            f'    out.putStrLn ("{BEGIN}" ++ module)\n'
            '    out.flush\n'
            '    replayFromImports module.toName\n'
            f'    out.putStrLn ("{OK}" ++ module)\n'
            '    out.flush\n')



def completed(text,modules):
    done=[];begun=None
    for line in text.splitlines():
        if line.startswith(BEGIN):
            name=line[len(BEGIN):]
            if begun is not None or len(done)>=len(modules)or name!=modules[len(done)]:
                raise ValueError('unexpected stock replay start marker')
            begun=name
        elif line.startswith(OK):
            name=line[len(OK):]
            if name!=begun:raise ValueError('stock replay completion without matching start')
            done.append(name);begun=None
    return done,begun


def topological(measurement):
    scope=json.loads((measurement/'module-closure.json').read_text())
    selected=set(scope['root_closure'])|set(scope['dependency_closure'])
    root=set(scope['root_closure'])
    db=sqlite3.connect('file:'+str(measurement/'imports.sqlite3')+'?mode=ro',uri=True)
    graph={m:set(json.loads(imports))for m,imports in db.execute('SELECT name,imports FROM modules')if m in selected};db.close()
    reverse={m:[]for m in graph};degree={};nodes=set(graph)
    for name,deps in graph.items():
        if deps-nodes:raise ValueError('incomplete compiled import graph')
        degree[name]=len(deps)
        for dep in deps:reverse[dep].append(name)
    pending=[m for m,n in degree.items()if n==0];heapq.heapify(pending);ordered=[];seen=0
    while pending:
        name=heapq.heappop(pending);seen+=1
        if name in root:ordered.append(name)
        for user in reverse[name]:
            degree[user]-=1
            if degree[user]==0:heapq.heappush(pending,user)
    if seen!=len(graph)or len(ordered)!=len(root):raise ValueError('compiled import cycle')
    return ordered


def run(args):
    guard=active()
    if guard is None:raise ValueError('guarded external volume required')
    guard.check(args.out)
    project=args.project.resolve();out=args.out.absolute()
    if project==out or project in out.parents or out in project.parents:raise ValueError('project and evidence must be disjoint')
    lock=(Path(os.environ['STAGE1_EXTERNAL_VOLUME'])/'stage2-runs/fold-s2-1205/heavy.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out.mkdir(parents=True,exist_ok=True);runner=ArchiveRunner(out,args.seconds)
    signal.signal(signal.SIGTERM,runner.stop);signal.signal(signal.SIGINT,runner.stop)
    checker=args.toolchain/'src/lean/LeanChecker.lean'
    if sha(checker)!=STOCK_SHA:raise ValueError('stock checker source differs from the approved pin')
    os.environ.update(PATH=str(args.toolchain/'bin')+':/opt/homebrew/bin:/usr/bin:/bin',
                      LEAN_SYSROOT=str(args.toolchain),LEAN_NUM_THREADS='1')
    os.environ.pop('ELAN_TOOLCHAIN',None)
    version=runner.run('kernel-compiler-version',[str(args.toolchain/'bin/lean'),'--version'],project)
    actual=(out/version['log']).read_text()
    if 'version 4.33.1,'not in actual or '819816b2e0a3bf405af45ae5c7af2491d8f5bee6'not in actual:
        raise ValueError('kernel replay requires the exact 4.33.1 compiler')
    paths=[project/'.lake/build/lib/lean']
    paths += [p/'.lake/build/lib/lean'for p in(project/'.lake/packages').iterdir()if(p/'.lake/build/lib/lean').is_dir()]
    os.environ['LEAN_PATH']=os.pathsep.join(map(str,paths+[args.toolchain/'lib/lean']))
    identity=dict(project=str(project),checker_source_sha256=STOCK_SHA,
                  compiler_sha256=sha(args.toolchain/'bin/lean'),
                  copy_manifest_sha256=sha(args.baseline_copy/'copy-manifest.sha256'),
                  module_closure_sha256=sha(args.measurement/'module-closure.json'))
    ident=out/'identity.json'
    if ident.exists():
        if json.loads(ident.read_text())!=identity:raise ValueError('kernel checkpoint identity differs')
    else:atomic(ident,identity)
    order=topological(args.measurement)
    db=connect(out/'kernel.sqlite3')
    db.execute('CREATE TABLE IF NOT EXISTS checked(module TEXT PRIMARY KEY, sha TEXT, receipt TEXT)')
    reference=sqlite3.connect('file:'+str(args.baseline_copy/'copy.sqlite3')+'?mode=ro',uri=True)
    def fingerprint(module):
        rel='.lake/build/lib/lean/'+module.replace('.','/')+'.olean'
        expected=reference.execute('SELECT sha FROM files WHERE path=?',(rel,)).fetchone()
        if expected is None or sha(project/rel)!=expected[0]:raise ValueError('compiled kernel input differs: '+module)
        for suffix in ['.server','.private']:
            extra=Path(str(project/rel)+suffix)
            if extra.exists():raise ValueError('unexpected root compiled part: '+str(extra))
        return expected[0]
    done=set()
    for module,digest,_ in db.execute('SELECT * FROM checked'):
        if fingerprint(module)!=digest:raise ValueError('previous kernel evidence input changed: '+module)
        done.add(module)
    began=time.monotonic();error=None
    try:
        while True:
            runner.check(out)
            batch=[m for m in order if m not in done][:args.chunk_size]
            if not batch:break
            fingerprints={m:fingerprint(m)for m in batch}
            prefix=out/f'{time.time_ns()}-kernel'
            source=prefix.with_suffix('.lean');output=prefix.with_suffix('.markers');stdout=prefix.with_suffix('.stdout')
            if output.exists():raise ValueError('kernel marker output already exists')
            source.write_text(script(batch,marker_output=output));failure=None;receipt=None
            try:
                with runner.phase('stock kernel chunk',args.chunk_seconds):
                    receipt=runner.run('kernel-chunk',[str(args.toolchain/'bin/lean'),
                        '--tstack=400000','-DElab.async=false',str(source)],project,output=stdout)
            except (BudgetExceeded,CommandFailed)as exc:failure=exc
            if output.exists():
                with output.open('rb')as handle:os.fsync(handle.fileno())
            text=output.read_text()if output.exists()else''
            checked,incomplete=completed(text,batch)
            if failure is None and checked!=batch:raise ValueError('stock checker omitted a requested module')
            chunk=dict(modules=batch,checked=checked,incomplete=incomplete,
                       module_sha256=fingerprints,source_sha256=sha(source),
                       error=str(failure)if failure else None,receipt=receipt,
                       output=str(output),output_sha256=sha(output)if output.exists()else None,
                       stock_checker_source_sha256=STOCK_SHA,script_format='v2-sidecar-markers',
                       stdout=str(stdout),stdout_sha256=sha(stdout)if stdout.exists()else None)
            evidence=prefix.with_suffix('.checkpoint.json');atomic(evidence,chunk)
            with db:db.executemany('INSERT INTO checked VALUES (?,?,?)',[(m,fingerprints[m],str(evidence))for m in checked])
            done.update(checked)
            atomic(out/'progress.json',dict(complete=len(done)==len(order),full_gate_passed=False,
                checked_modules=len(done),total_modules=len(order),remaining_modules=len(order)-len(done),
                invocation_wall_seconds=time.monotonic()-began,peak_rss_bytes=runner.peak*1024,
                minimum_internal_free=guard.minimum_internal_free,minimum_external_free=runner.minimum_free_bytes,
                remaining_gates=['build freshness','five axiom audits','exact statement diff'],error=chunk['error']))
            if failure:raise failure
        return dict(complete=True,checked_modules=len(done),full_gate_passed=False)
    finally:db.close();reference.close()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['project','toolchain','measurement','baseline-copy','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--seconds',type=int,default=7200);p.add_argument('--chunk-size',type=int,default=16)
    p.add_argument('--chunk-seconds',type=int,default=1200)
    a=p.parse_args(argv)
    if not 1<=a.chunk_size<=256:p.error('chunk size must be 1..256')
    print(json.dumps(run(a)),flush=True)


if __name__=='__main__':main()
