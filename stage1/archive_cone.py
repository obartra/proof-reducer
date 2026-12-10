"""Checkpointed declaration-dependency measurement; never imports Main."""
import argparse
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import signal
import sqlite3
import sys
import time
import zlib

from .adapter import HELPER
from .archive import TARGETS, compiled_locations, connect
from .reader import source as profiled_source
from .runtime import Runner, atomic, sha
from .stream import key, load_batch, import_order, resolve_many
from .volume_guard import active


def scheduled_source():
    text=profiled_source(HELPER.read_text())
    old='    pending := pending ++ (md.imports.map (·.module.toString)).reverse'
    if text.count(old)!=1:raise ValueError('native stream scheduling template changed')
    return text.replace(old,'    pure () -- imports are scheduled from the frozen compiled graph')


def compile_reader(project,toolchain,out,runner):
    source=scheduled_source();folder=out/'reader';folder.mkdir(exist_ok=True)
    lean=folder/'Native.lean';binary=folder/'Native';c=folder/'Native.c'
    identity=folder/'identity.json'
    expected=hashlib.sha256(source.encode()).hexdigest()
    if identity.exists():
        old=json.loads(identity.read_text())
        if old['source_sha256']!=expected or sha(binary)!=old['binary_sha256']:
            raise ValueError('retained cone reader identity changed')
        return binary
    version=runner.run('cone-compiler-version',[str(toolchain/'bin/lean'),'--version'],project)
    actual=(out/version['log']).read_text()
    if 'version 4.33.1,'not in actual or '819816b2e0a3bf405af45ae5c7af2491d8f5bee6'not in actual:
        raise ValueError('cone reader requires the exact 4.33.1 compiler')
    lean.write_text(source)
    runner.run('compile-cone-lean',[str(toolchain/'bin/lean'),'--root='+str(folder),
               '--c='+str(c),str(lean)],project)
    runner.run('compile-cone-native',[str(toolchain/'bin/leanc'),'-O2',str(c),'-o',str(binary)],project)
    atomic(identity,dict(source_sha256=expected,binary_sha256=sha(binary)))
    return binary


def run(args):
    guard=active()
    if guard is None:raise ValueError('guarded external volume required')
    guard.check(args.out)
    source=args.project.resolve();out=args.out.absolute()
    if source==out or source in out.parents or out in source.parents:
        raise ValueError('project and cone output must be disjoint')
    lock=(Path(os.environ['STAGE1_EXTERNAL_VOLUME'])/'stage2-runs/fold-s2-1205/heavy.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out.mkdir(parents=True,exist_ok=True)
    runner=Runner(out,args.seconds)
    signal.signal(signal.SIGTERM,runner.stop);signal.signal(signal.SIGINT,runner.stop)
    os.environ.update(PATH=str(args.toolchain/'bin')+':/opt/homebrew/bin:/usr/bin:/bin',
                      LEAN_SYSROOT=str(args.toolchain),LEAN_NUM_THREADS='1')
    for k in ['ELAN_TOOLCHAIN','LEAN_PATH']:os.environ.pop(k,None)
    meta=json.loads((args.measurement/'module-closure.json').read_text())
    if meta['project']!=str(source):raise ValueError('compiled graph belongs to another project')
    locations=compiled_locations(source,args.toolchain)
    wanted=set(meta['root_closure'])|set(meta['dependency_closure'])
    paths=[source/'.lake/build/lib/lean']
    packages=source/'.lake/packages'
    paths += [p/'.lake/build/lib/lean' for p in packages.iterdir()
              if (p/'.lake/build/lib/lean').is_dir()] if packages.is_dir() else []
    paths.append(args.toolchain/'lib/lean')
    os.environ['LEAN_PATH']=os.pathsep.join(map(str,paths))
    with runner.phase('compile',180):binary=compile_reader(source,args.toolchain,out,runner)
    identity=dict(project=str(source),toolchain=str(args.toolchain),reader_sha256=sha(binary),
                  compiled_graph_sha256=sha(args.measurement/'module-closure.json'),targets=args.targets)
    ident=out/'identity.json'
    if ident.exists():
        if json.loads(ident.read_text())!=identity:raise ValueError('cone checkpoint identity differs')
    else:atomic(ident,identity)
    db=connect(out/'cone.sqlite3')
    db.executescript('''
      CREATE TABLE IF NOT EXISTS modules(name TEXT PRIMARY KEY,indexed INTEGER,imports TEXT);
      CREATE INDEX IF NOT EXISTS modules_pending ON modules(indexed,name);
      CREATE TABLE IF NOT EXISTS declarations(id TEXT,owner TEXT,edges BLOB,kind TEXT,type_hash TEXT,
                                             PRIMARY KEY(id,owner));
      CREATE TABLE IF NOT EXISTS frontier(id TEXT PRIMARY KEY,visited INTEGER DEFAULT 0,owner TEXT);
      CREATE INDEX IF NOT EXISTS frontier_pending ON frontier(visited,id);
    ''')
    headers=sqlite3.connect('file:'+str(args.measurement/'imports.sqlite3')+'?mode=ro',uri=True)
    rows=[(m,0,imports)for m,imports in headers.execute('SELECT name,imports FROM modules')if m in wanted]
    db.executemany('INSERT OR IGNORE INTO modules VALUES (?,?,?)',rows);db.commit();headers.close()
    began=time.monotonic();reader_seconds=ingest_seconds=0
    indexed_total=db.execute('SELECT count(*)FROM modules WHERE indexed=1').fetchone()[0]
    record_total=db.execute('SELECT count(*)FROM declarations').fetchone()[0]
    visited_total=db.execute('SELECT count(*)FROM frontier WHERE visited=1').fetchone()[0]

    def progress(stage,complete=False):
        atomic(out/'progress.json',dict(stage=stage,complete=complete,
            indexed_modules=indexed_total,total_modules=len(wanted),compiled_records=record_total,
            visited_declarations=visited_total,
            invocation_wall_seconds=time.monotonic()-began,reader_seconds=reader_seconds,
            ingest_seconds=ingest_seconds,peak_rss_bytes=runner.peak*1024,
            minimum_internal_free=guard.minimum_internal_free,minimum_external_free=runner.minimum_free_bytes))

    try:
        with runner.phase('compiled dependency extraction',args.index_seconds):
            while True:
                runner.check(out)
                pending=[r[0]for r in db.execute('SELECT name FROM modules WHERE indexed=0 ORDER BY name LIMIT 256')]
                if not pending:break
                batch=[];size=0
                for module in pending:
                    amount=locations[module][2]
                    if batch and size+amount>384*1024**2:break
                    batch.append(module);size+=amount
                prefix=out/f'{time.time_ns()}-batch'
                request=prefix.with_suffix('.request.json');output=prefix.with_suffix('.jsonl.gz')
                atomic(request,dict(modules=batch,indexed=[]))
                runner.space_estimates['export']=max(1_000_000_000,4*size)
                command=[sys.executable,'-B',str(Path(__file__).with_name('stream_capture.py')),
                         str(output),str(binary),'stream',str(request),'-']
                receipt=runner.run('export-compiled-dependencies',command,source)
                reader_seconds+=receipt['wall_seconds'];start=time.monotonic()
                completed_modules=[]
                def observed(stream):
                    for line in stream:
                        if '"module":'in line:
                            header=json.loads(line)
                            if header['module']not in wanted or set(header['imports'])-wanted:
                                raise ValueError('compiled import scope changed since the frozen header graph')
                        elif line.startswith('{"complete":'):
                            completed_modules.append(json.loads(line)['complete'])
                        yield line
                before_changes=db.total_changes
                try:
                    with gzip.open(output,'rt')as stream:
                        load_batch(db,observed(stream),batch,lambda:runner.check(out),compact=True)
                except BaseException:
                    db.rollback();raise
                ingest_seconds+=time.monotonic()-start
                indexed_total+=len(completed_modules)
                # All imports were preseeded above; total_changes consists of
                # declaration inserts plus one module update per completion.
                record_total+=db.total_changes-before_changes-len(completed_modules)
                # Durability is per module in load_batch. Counting a growing
                # declaration table after every batch adds quadratic telemetry
                # work; the human-readable status needs only a 10 s refresh.
                if time.monotonic()-getattr(run,'last_progress',0)>10:
                    progress('index');run.last_progress=time.monotonic()
        order=import_order(db,['Main'])
        db.executemany('INSERT OR IGNORE INTO frontier(id)VALUES(?)',[(key(n.split('.')),)for n in args.targets]);db.commit()
        with runner.phase('dependency frontier',args.frontier_seconds):
            while True:
                runner.check(out)
                pending=[r[0]for r in db.execute('SELECT id FROM frontier WHERE visited=0 LIMIT 256')]
                if not pending:break
                resolved=resolve_many(db,pending,order);additions=set();updates=[]
                for ident in pending:
                    owner,edges=resolved[ident]
                    additions.update(key(edge)for edge in json.loads(zlib.decompress(edges)))
                    updates.append((owner,ident))
                with db:
                    db.executemany('INSERT OR IGNORE INTO frontier(id)VALUES(?)',[(n,)for n in additions])
                    db.executemany('UPDATE frontier SET visited=1,owner=? WHERE id=?',updates)
                visited_total+=len(pending)
                if time.monotonic()-getattr(run,'last_progress',0)>10:
                    progress('frontier');run.last_progress=time.monotonic()
        owners={r[0]for r in db.execute('SELECT DISTINCT owner FROM frontier')}
        root=set(meta['root_closure']);used=root&owners
        metrics=sqlite3.connect('file:'+str(args.measurement/'source-metrics.sqlite3')+'?mode=ro',uri=True)
        total=dict(modules=0,lines=0,leanlean_tokens=0,physical_lines=0)
        selected=total.copy()
        for module,lines,tokens,physical in metrics.execute('SELECT module,lines,tokens,physical_lines FROM metrics'):
            for dest in ([total,selected]if module in used else[total]):
                for field,value in [('modules',1),('lines',lines),('leanlean_tokens',tokens),('physical_lines',physical)]:dest[field]+=value
        metrics.close();runner.check(out)
        result=dict(complete=True,scope='canonical declaration-owner modules of target dependency cone, including generated families',
            whole_package=total,proof_owner_modules=selected,
            outside_proof_owner_modules={k:total[k]-selected[k]for k in total},
            import_closure_root_modules=len(root),target_cone_declarations=db.execute('SELECT count(*)FROM frontier').fetchone()[0],
            unique_compiled_declarations=db.execute('SELECT count(DISTINCT id)FROM declarations').fetchone()[0],
            used_root_modules=sorted(used),unused_root_owner_modules=sorted(root-used),
            axiom_names=[json.loads(r[0])for r in db.execute("SELECT DISTINCT f.id FROM frontier f JOIN declarations d ON d.id=f.id WHERE d.kind='axiom'")],
            no_source_changes=True,not_a_gate=True)
        atomic(out/'module-cone.json',result);progress('complete',True)
        return {k:v for k,v in result.items()if not isinstance(v,list)}
    finally:db.close()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',type=Path,required=True);p.add_argument('--toolchain',type=Path,required=True)
    p.add_argument('--measurement',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--targets',nargs='+',default=TARGETS)
    p.add_argument('--seconds',type=int,default=10800);p.add_argument('--index-seconds',type=int,default=7200)
    p.add_argument('--frontier-seconds',type=int,default=3600)
    print(json.dumps(run(p.parse_args(argv))),flush=True)


if __name__=='__main__':main()
