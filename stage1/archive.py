"""Resumable archive-cache copy and compiled-import measurement.

No project elaboration and no importModules: the native reader opens individual
compiled files. Checkpoints and all mutable output belong on the guarded volume.
"""
import argparse
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import shutil
import sqlite3
import stat
import time

from .runtime import Runner, atomic, sha, copy_budget
from .core import metrics

TARGETS = ['riemannHypothesis','riemannZeta_eq_zero_re',
           'LFunction_ne_zero_of_half_lt_re','LFunction_eq_zero_re',
           'LFunction_eq_zero_re_of_isPrimitive']


def connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    return db


def copy_tree(source, destination, evidence, runner, chunk=256, link_map=None, clone_from=None):
    """Hash the source stream and reread the destination before committing it."""
    source, destination = source.resolve(), destination.absolute()
    link_map = link_map or {}
    if source == destination or source in destination.parents or destination in source.parents:
        raise ValueError("copy destination must be separate from the source")
    if runner.external:
        runner.external.check(destination)
    destination.mkdir(parents=True, exist_ok=True)
    runner.check(destination)
    db = connect(evidence / "copy.sqlite3")
    reference=None;clonefile=None
    if clone_from:
        reference=sqlite3.connect('file:'+str(clone_from/'copy.sqlite3')+'?mode=ro',uri=True)
        identity=reference.execute('SELECT destination FROM identity').fetchone()
        if identity!=(str(source),):raise ValueError('clone source does not match its verified copy receipt')
        libc=ctypes.CDLL(None,use_errno=True)
        clonefile=libc.clonefile
        clonefile.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int]
        clonefile.restype=ctypes.c_int
    db.execute("CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, size INTEGER, sha TEXT, mtime INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS identity(source TEXT, destination TEXT)")
    identity = [(str(source), str(destination))]
    previous = db.execute("SELECT * FROM identity").fetchall()
    if previous and previous != identity:
        raise ValueError("checkpoint belongs to another copy")
    if not previous:
        db.executemany("INSERT INTO identity VALUES (?,?)", identity)
        db.commit()
    began = time.monotonic()
    copied = reused = byte_count = count = 0
    last_check = 0
    dirty_dirs=set()

    def check():
        nonlocal last_check
        if time.monotonic() - last_check > .5:
            runner.check(destination)
            last_check = time.monotonic()

    def digest(path):
        h = hashlib.sha256()
        with path.open("rb") as f:
            while data := f.read(4 * 1024**2):
                check()
                h.update(data)
        return h.hexdigest()

    def checkpoint(complete=False):
        for directory in dirty_dirs:
            descriptor=os.open(directory,os.O_RDONLY)
            try:os.fsync(descriptor)
            finally:os.close(descriptor)
        dirty_dirs.clear()
        db.commit()
        totals = db.execute("SELECT count(*), coalesce(sum(size),0) FROM files").fetchone()
        atomic(evidence / "copy-progress.json", dict(
            complete=complete, source=str(source), destination=str(destination),
            method='APFS clone from verified immutable source' if reference else 'source stream SHA-256 plus destination reread',
            verified_files=totals[0], verified_bytes=totals[1],
            invocation_copied=copied, invocation_reused=reused,
            wall_seconds=time.monotonic()-began, peak_rss_kib=runner.peak,
            minimum_external_free=runner.minimum_free_bytes,
            minimum_internal_free=runner.external.minimum_internal_free if runner.external else None))

    try:
        for directory, dirs, files in os.walk(source, followlinks=False):
            dirs.sort(); files.sort()
            relative = Path(directory).relative_to(source)
            out = destination / relative
            check()
            new_directory=not out.exists()
            out.mkdir(parents=True, exist_ok=True)
            if new_directory:dirty_dirs.update([out,out.parent])
            for name in list(dirs):
                if (Path(directory) / name).is_symlink():
                    dirs.remove(name); files.append(name)
            for name in files:
                src, dst = Path(directory) / name, out / name
                rel = (relative / name).as_posix()
                info = src.lstat()
                if stat.S_ISLNK(info.st_mode):
                    if reference:
                        old_link=reference.execute('SELECT sha FROM files WHERE path=?',(rel,)).fetchone()
                        if old_link!=('symlink:'+os.readlink(src),):
                            raise ValueError(f'verified clone source link changed: {rel}')
                    target = (source/link_map[rel]).resolve(strict=True) if rel in link_map else src.resolve(strict=True)
                    if not target.is_relative_to(source):
                        raise ValueError(f"external symlink in source: {rel}")
                    link = os.path.relpath(destination / target.relative_to(source), dst.parent)
                    if dst.is_symlink():
                        if os.readlink(dst) != link:
                            raise ValueError(f"changed destination symlink: {rel}")
                    elif dst.exists():
                        raise ValueError(f"destination type mismatch: {rel}")
                    else:
                        dst.symlink_to(link)
                        dirty_dirs.add(out)
                    db.execute("INSERT OR REPLACE INTO files VALUES (?,?,?,?)",
                               (rel, 0, 'symlink:'+link, dst.lstat().st_mtime_ns))
                elif stat.S_ISREG(info.st_mode):
                    trusted=reference.execute('SELECT size,sha,mtime FROM files WHERE path=?',(rel,)).fetchone() if reference else None
                    if reference and (trusted is None or (info.st_size,info.st_mtime_ns)!=(trusted[0],trusted[2])):
                        raise ValueError(f'verified clone source changed: {rel}')
                    old = db.execute("SELECT size,sha,mtime FROM files WHERE path=?", (rel,)).fetchone()
                    if old and dst.is_file() and not dst.is_symlink() and (
                            dst.stat().st_size, dst.stat().st_mtime_ns) == (old[0],old[2]):
                        reused += 1
                        continue
                    check()
                    runner.external.check(destination, need=16384 if reference else info.st_size) if runner.external else runner.check(destination)
                    # A lost checkpoint can leave a complete file: verify rather
                    # than overwrite it. Partial output is exclusively our scratch.
                    expected = None
                    if dst.exists():
                        if dst.is_symlink() or not dst.is_file():
                            raise ValueError(f"unsafe destination type: {rel}")
                        expected = digest(src)
                        if dst.stat().st_size != info.st_size or digest(dst) != expected:
                            raise ValueError(f"uncheckpointed destination differs: {rel}")
                        reused += 1
                    else:
                        if clonefile:
                            if clonefile(os.fsencode(src),os.fsencode(dst),0):
                                raise OSError(ctypes.get_errno(),f'exclusive APFS clone failed: {rel}')
                            os.utime(dst,ns=(info.st_atime_ns,info.st_mtime_ns))
                            expected=trusted[1]
                            dirty_dirs.add(out)
                            copied+=1;byte_count+=info.st_size
                            db.execute('INSERT OR REPLACE INTO files VALUES (?,?,?,?)',
                                       (rel,info.st_size,expected,dst.stat().st_mtime_ns))
                            count+=1
                            if count%chunk==0:checkpoint()
                            continue
                        pending = dst.with_name(dst.name + '.copy-pending')
                        if pending.is_symlink():
                            raise ValueError("copy scratch is a symlink")
                        h = hashlib.sha256()
                        with src.open('rb') as inp, pending.open('wb') as output:
                            while data := inp.read(4 * 1024**2):
                                check(); h.update(data); output.write(data)
                            output.flush(); os.fsync(output.fileno())
                        expected = h.hexdigest()
                        if digest(pending) != expected:
                            raise ValueError(f"copy checksum mismatch: {rel}")
                        os.chmod(pending, stat.S_IMODE(info.st_mode) | stat.S_IWUSR)
                        os.utime(pending, ns=(info.st_atime_ns, info.st_mtime_ns))
                        pending.replace(dst)
                        dirty_dirs.add(out)
                        copied += 1
                        byte_count += info.st_size
                    db.execute("INSERT OR REPLACE INTO files VALUES (?,?,?,?)",
                               (rel,info.st_size,expected,dst.stat().st_mtime_ns))
                else:
                    raise ValueError(f"non-regular archive entry: {rel}")
                count += 1
                if count % chunk == 0:
                    checkpoint()
        checkpoint()
        pending_manifest=evidence/'copy-manifest.sha256.pending'
        with pending_manifest.open('w') as stream:
            for path, digest_value in db.execute('SELECT path,sha FROM files ORDER BY path'):
                stream.write(f'{digest_value}  {path}\n')
            stream.flush();os.fsync(stream.fileno())
        pending_manifest.replace(evidence/'copy-manifest.sha256')
        checkpoint(True)
        return json.loads((evidence/'copy-progress.json').read_text())
    finally:
        db.commit(); db.close()
        if reference:reference.close()


def emit_closure(project,destination,copy_evidence,measurement,evidence,runner):
    project=project.resolve();destination=destination.absolute()
    closure=json.loads((measurement/'module-closure.json').read_text())
    if closure['outside_root_modules']:
        raise ValueError('this archive cache emitter expects a complete root closure; use the trimmer for a nonempty module cut')
    if str(project.resolve())!=closure['project']:
        raise ValueError('closure measurement belongs to another project')
    parent=destination.parent
    while not parent.exists():parent=parent.parent
    if project.stat().st_dev!=parent.stat().st_dev:
        raise ValueError('closure cache clone must stay on the same APFS volume')
    need,basis=copy_budget(project,clone=True)
    runner.admit('clone-closure',destination,need,basis=basis)
    result=copy_tree(project,destination,evidence,runner,clone_from=copy_evidence)
    atomic(evidence/'closure-emission.json',dict(complete=True,project=str(destination),
        module_pass_removed=0,source_plan='no source changes; every root module is in the compiled import closure',
        copy=result))
    return result


def compiled_locations(project, toolchain):
    roots = [('root', project / '.lake/build/lib/lean')]
    packages=project/'.lake/packages'
    roots += [(p.name,p/'.lake/build/lib/lean')
              for p in sorted(packages.iterdir()) if p.is_dir()] if packages.is_dir() else []
    roots.append(('toolchain',toolchain/'lib/lean'))
    found = {}
    for package, root in roots:
        for directory, dirs, files in os.walk(root):
            dirs.sort()
            for name in sorted(files):
                if not name.endswith('.olean'):
                    continue
                path = Path(directory)/name
                module = '.'.join(path.relative_to(root).with_suffix('').parts)
                if module in found:
                    raise ValueError(f'ambiguous compiled module: {module}')
                size = path.stat().st_size
                for suffix in ('.server','.private'):
                    part = Path(str(path)+suffix)
                    if part.exists(): size += part.stat().st_size
                found[module] = (path,package,size)
    return found


def module_closure(graph, roots):
    seen, pending = set(), list(roots)
    while pending:
        module = pending.pop()
        if module in seen: continue
        if module not in graph:
            raise ValueError(f'missing compiled imports for {module}')
        seen.add(module);pending.extend(graph[module])
    return seen


def import_index(project, toolchain, reader, evidence, runner):
    if (project/'lean-toolchain').read_text().strip()!='leanprover/lean4:v4.33.1':
        raise ValueError('compiled archive measurement requires the 4.33.1 project pin')
    identity=dict(project=str(project.resolve()),toolchain=str(toolchain.resolve()),reader_sha256=sha(reader))
    identity_file=evidence/'imports-identity.json'
    if identity_file.exists():
        if json.loads(identity_file.read_text())!=identity:
            raise ValueError('compiled-import checkpoint identity changed')
    elif (evidence/'imports.sqlite3').exists():
        raise ValueError('existing compiled-import checkpoint has no identity receipt')
    else:atomic(identity_file,identity)
    locations = compiled_locations(project,toolchain)
    db = connect(evidence/'imports.sqlite3')
    db.execute('CREATE TABLE IF NOT EXISTS modules(name TEXT PRIMARY KEY, imports TEXT, records INTEGER, package TEXT)')
    done = {r[0] for r in db.execute('SELECT name FROM modules')}
    pending = [m for m in sorted(locations) if m not in done]
    began = time.monotonic(); batch_id = 0
    while pending:
        runner.check(evidence)
        batch, size = [],0
        for module in pending:
            amount = locations[module][2]
            if batch and (len(batch)>=256 or size+amount>384*1024**2): break
            if amount>384*1024**2: raise ValueError(f'single compiled module exceeds bound: {module}')
            batch.append(module);size+=amount
        batch_id += 1
        # Unique evidence names survive interrupted and repeated invocations.
        prefix = evidence/f'{time.time_ns()}-imports-{batch_id:06}'
        request, output = prefix.with_suffix('.request.json'),prefix.with_suffix('.jsonl')
        atomic(request,[dict(module=m,path=str(locations[m][0])) for m in batch])
        runner.admit('read-compiled-imports',evidence,16*1024**2,
                     basis='bounded metadata-only reader output')
        runner.run('read-compiled-imports',[str(reader),str(request),str(output)],evidence)
        rows = [json.loads(line) for line in output.read_text().splitlines()]
        if [r['module'] for r in rows] != batch:
            raise ValueError('compiled reader returned incomplete or reordered modules')
        with db:
            db.executemany('INSERT INTO modules VALUES (?,?,?,?)',[
                (r['module'],json.dumps(r['imports']),r['compiled_records'],locations[r['module']][1]) for r in rows])
        done.update(batch);pending=pending[len(batch):]
        atomic(evidence/'imports-progress.json',dict(complete=not pending,indexed=len(done),
            total=len(locations),remaining=len(pending),invocation_wall_seconds=time.monotonic()-began,
            peak_rss_kib=runner.peak,minimum_external_free=runner.minimum_free_bytes))
    graph = {m:json.loads(imports) for m,imports in db.execute('SELECT name,imports FROM modules')}
    closure = module_closure(graph,['Main'])
    root = {m for m,loc in locations.items() if loc[1]=='root'}
    result = dict(complete=True,scope='compiled import closure of the five targets owned by Main',
                  total_root_modules=len(root),closure_root_modules=len(root&closure),
                  outside_root_modules=len(root-closure),all_imported_modules=len(closure),
                  root_closure=sorted(root&closure),outside_closure=sorted(root-closure),
                  dependency_closure=sorted(closure-root),reader_sha256=sha(reader),
                  project=str(project),toolchain=str(toolchain))
    atomic(evidence/'module-closure.json',result)
    db.close()
    return {k:v for k,v in result.items() if not isinstance(v,list)}


def source_measure(project,evidence,runner):
    closure=json.loads((evidence/'module-closure.json').read_text())
    kept=set(closure['root_closure'])
    db=connect(evidence/'source-metrics.sqlite3')
    db.execute('CREATE TABLE IF NOT EXISTS metrics(module TEXT PRIMARY KEY, sha TEXT, lines INTEGER, tokens INTEGER, bytes INTEGER, physical_lines INTEGER)')
    done={r[0] for r in db.execute('SELECT module FROM metrics')}
    source=project/'src'; began=time.monotonic(); n=0
    for directory,dirs,files in os.walk(source):
        dirs.sort()
        for name in sorted(files):
            if not name.endswith('.lean'): continue
            path=Path(directory)/name
            module='.'.join(path.relative_to(source).with_suffix('').parts)
            if module in done: continue
            runner.check(evidence)
            data=path.read_bytes(); row=metrics(data)
            db.execute('INSERT INTO metrics VALUES (?,?,?,?,?,?)',(module,hashlib.sha256(data).hexdigest(),
                row['lines'],row['leanlean_tokens'],len(data),len(data.splitlines())))
            n+=1
            if n%256==0:
                db.commit()
                atomic(evidence/'source-progress.json',dict(complete=False,
                    measured=db.execute('SELECT count(*) FROM metrics').fetchone()[0],
                    invocation_wall_seconds=time.monotonic()-began))
    db.commit()
    whole=dict(modules=0,lines=0,leanlean_tokens=0,bytes=0,physical_lines=0)
    selected=whole.copy()
    for module,lines,tokens,size,physical in db.execute('SELECT module,lines,tokens,bytes,physical_lines FROM metrics'):
        for totals in ([whole,selected] if module in kept else [whole]):
            for key,amount in [('modules',1),('lines',lines),('leanlean_tokens',tokens),('bytes',size),('physical_lines',physical)]:
                totals[key]+=amount
    imports=sqlite3.connect('file:'+str(evidence/'imports.sqlite3')+'?mode=ro',uri=True)
    compiled=imports.execute("SELECT name,records FROM modules WHERE package='root'").fetchall()
    whole['compiled_records']=sum(n for _,n in compiled)
    selected['compiled_records']=sum(n for module,n in compiled if module in kept)
    imports.close()
    if whole['modules']!=closure['total_root_modules'] or selected['modules']!=len(kept):
        raise ValueError('source metrics and compiled inventory disagree')
    result=dict(complete=True,whole_package=whole,closure=selected,
                module_pass_reduction={k:whole[k]-selected[k] for k in whole},
                declaration_pass_reduction={k:0 for k in whole},
                metric_sha256=sha(Path(__file__).with_name('leanlean_tokens.py')),
                invocation_wall_seconds=time.monotonic()-began,peak_rss_kib=runner.peak,
                minimum_external_free=runner.minimum_free_bytes)
    atomic(evidence/'size.json',result);db.close()
    atomic(evidence/'source-progress.json',dict(complete=True,measured=whole['modules'],
        invocation_wall_seconds=time.monotonic()-began))
    return result


def verify_receipts(project,copy_evidence,cache_receipts,source_manifest,evidence,runner):
    db=sqlite3.connect('file:'+str(copy_evidence/'copy.sqlite3')+'?mode=ro',uri=True)
    copied={p:(size,digest,mtime) for p,size,digest,mtime in db.execute('SELECT * FROM files')}
    cache=sqlite3.connect('file:'+str(cache_receipts)+'?mode=ro',uri=True)
    outputs=modules=0; mismatches=[]
    for module,state in cache.execute('SELECT name,state FROM completed ORDER BY name'):
        if modules%256==0:runner.check(evidence)
        record=json.loads(state)
        for original,digest in record['outputs'].items():
            marker='/.lake/build/'
            if marker not in original:raise ValueError('unknown restored-cache output path')
            relative='.lake/build/'+original.split(marker,1)[1]
            if relative not in copied or copied[relative][1]!=digest:
                mismatches.append(dict(module=module,path=relative,reason='cache output hash differs'))
            outputs+=1
        modules+=1
    original=json.loads(source_manifest.read_text())
    for relative,digest in original['file_hashes'].items():
        if relative not in copied or copied[relative][1]!=digest:
            mismatches.append(dict(path=relative,reason='original source hash differs'))
    # A recorded copy hash is valid only for the file version reread at copying.
    for i,(relative,(size,digest,mtime)) in enumerate(copied.items()):
        if i%256==0:runner.check(evidence)
        path=project/relative
        if digest.startswith('symlink:'):
            if not path.is_symlink() or os.readlink(path)!=digest[len('symlink:'):]:
                mismatches.append(dict(path=relative,reason='copied link changed'))
        elif not path.is_file() or path.is_symlink() or (path.stat().st_size,path.stat().st_mtime_ns)!=(size,mtime):
            mismatches.append(dict(path=relative,reason='copied file version changed'))
    result=dict(passed=not mismatches,cache_modules=modules,cache_outputs=outputs,
                original_source_files=len(original['file_hashes']),copied_entries=len(copied),
                archive_sha256=original['archive_sha256'],mismatches=mismatches,
                cache_receipts_sha256=sha(cache_receipts),source_manifest_sha256=sha(source_manifest),
                copy_manifest_sha256=sha(copy_evidence/'copy-manifest.sha256'))
    atomic(evidence/'cache-verification.json',result)
    cache.close();db.close()
    if mismatches:raise ValueError(f'{len(mismatches)} archive identity mismatches; see cache-verification.json')
    return result


def compile_reader(project,toolchain,evidence,runner):
    helper=Path(__file__).with_name('ArchiveReader.lean')
    c=evidence/'ArchiveReader.c';binary=evidence/'ArchiveReader'
    version=runner.run('archive-compiler-version',[str(toolchain/'bin/lean'),'--version'],project)
    actual=(evidence/version['log']).read_text()
    if ('version 4.33.1,' not in actual or
            '819816b2e0a3bf405af45ae5c7af2491d8f5bee6' not in actual):
        raise ValueError('archive reader requires the exact pinned 4.33.1 compiler')
    runner.run('compile-archive-reader-lean',[str(toolchain/'bin/lean'),
        '--root='+str(helper.parent),'--c='+str(c),str(helper)],project)
    runner.run('compile-archive-reader-native',[str(toolchain/'bin/leanc'),'-O2',str(c),'-o',str(binary)],project)
    result=dict(binary=str(binary),binary_sha256=sha(binary),source_sha256=sha(helper),
                toolchain=str(toolchain),version_receipt=version,
                peak_rss_kib=runner.peak,measurement_only=True)
    atomic(evidence/'reader.json',result)
    return result


def compiled_targets(project,toolchain,evidence,runner):
    db=sqlite3.connect('file:'+str(evidence/'imports.sqlite3')+'?mode=ro',uri=True)
    imports=json.loads(db.execute("SELECT imports FROM modules WHERE name='Main'").fetchone()[0]);db.close()
    prefix=evidence/f'{time.time_ns()}-compiled-targets'
    request=prefix.with_suffix('.request.json');output=prefix.with_suffix('.jsonl')
    atomic(request,dict(modules=['Main'],indexed=imports))
    runner.admit('archive-target-metadata',evidence,16*1024**2,
                 basis='Main-only compiled target metadata, bounded to one module')
    old=os.environ.get('LEAN_PATH')
    os.environ['LEAN_PATH']=str(project/'.lake/build/lib/lean')
    try:
        runner.run('archive-target-metadata',[str(toolchain/'bin/lean'),'--run',
            str(Path(__file__).with_name('Native.lean')),'stream',str(request),str(output)],project)
    finally:
        if old is None:os.environ.pop('LEAN_PATH',None)
        else:os.environ['LEAN_PATH']=old
    rows=[json.loads(line)for line in output.read_text().splitlines()]
    if [r['module']for r in rows if 'module'in r]!=['Main']:
        raise ValueError('target metadata reader traversed outside Main')
    records={tuple(r['key']):r for r in rows if 'key'in r}
    if any((name,)not in records or records[(name,)]['kind']!='theorem' for name in TARGETS):
        raise ValueError('a requested archive target is missing or is not a theorem')
    result=dict(targets=[dict(name=n,type_hash=records[(n,)]['typeHash'])for n in TARGETS],
                module='Main',measurement_only=True,
                note='Compiled target presence/kind confirmed without importing Main; not an exact statement or kernel gate.',
                output=str(output),output_sha256=sha(output))
    atomic(evidence/'compiled-targets.json',result)
    return result


def warm_build(project,toolchain,evidence,runner):
    # Never turn a cache miss into a source build: the original Lake setup
    # forest does not fit this volume. Only the candidate's metadata may change.
    os.environ.update(PATH=str(toolchain/'bin')+':/opt/homebrew/bin:/usr/bin:/bin',
                      LEAN_SYSROOT=str(toolchain),LEAN_NUM_THREADS='1')
    for key in ['ELAN_TOOLCHAIN','LEAN_PATH']:os.environ.pop(key,None)
    if (project/'lean-toolchain').read_text().strip()!='leanprover/lean4:v4.33.1':
        raise ValueError('warm archive check requires the 4.33.1 project pin')
    version=runner.run('warm-compiler-version',[str(toolchain/'bin/lean'),'--version'],project)
    actual=(evidence/version['log']).read_text()
    if 'version 4.33.1,'not in actual or '819816b2e0a3bf405af45ae5c7af2491d8f5bee6'not in actual:
        raise ValueError('warm archive check resolved another compiler')
    need,basis=copy_budget(project,clone=True)
    runner.space_estimates['build']=need
    receipt=runner.run('build-cache-freshness',[str(toolchain/'bin/lake'),
                       'build','--no-build','+Main'],project)
    result=dict(passed=True,source_rebuilds_allowed=False,receipt=receipt,
                note='Stock Lake warm build check only; kernel replay, axioms and exact statement checks are separate.')
    atomic(evidence/'warm-build.json',result)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation', choices=['copy','verify','emit','warm-build','reader','native-fixture','imports','targets','measure'])
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--destination', type=Path)
    p.add_argument('--toolchain', type=Path)
    p.add_argument('--reader', type=Path)
    p.add_argument('--native-test',default='ArchiveNativeFixtures')
    p.add_argument('--copy-evidence',type=Path)
    p.add_argument('--measurement',type=Path)
    p.add_argument('--cache-receipts',type=Path)
    p.add_argument('--source-manifest',type=Path)
    p.add_argument('--link-map',type=Path,
                   help='reviewed source-relative symlink replacements, recorded in copy evidence')
    p.add_argument('--evidence', type=Path, required=True)
    p.add_argument('--seconds', type=int, default=3600)
    p.add_argument('--growth-bytes', type=int, default=0,
                   help='full logical copy bytes plus metadata headroom, measured before admission')
    args = p.parse_args(argv)
    source=args.source.resolve();evidence=args.evidence.absolute()
    if source==evidence or source in evidence.parents or evidence in source.parents:
        p.error('source project and evidence trees must be disjoint')
    if args.destination:
        destination=args.destination.absolute()
        if (source==destination or source in destination.parents or destination in source.parents
                or evidence==destination or evidence in destination.parents or destination in evidence.parents):
            p.error('source, destination and evidence trees must be disjoint')
    if not os.getenv('STAGE1_EXTERNAL_VOLUME'):
        p.error('archive work requires the guarded external volume')
    from .volume_guard import active
    guard = active()
    guard.check(args.evidence)
    # Share the compiler/copy slot with the retained Stage 2 launchers.
    lock_path=Path(os.environ['STAGE1_EXTERNAL_VOLUME'])/'stage2-runs/fold-s2-1205/heavy.lock'
    lock=lock_path.open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    args.evidence.mkdir(parents=True, exist_ok=True)
    runner = Runner(args.evidence, args.seconds)
    began=time.monotonic()
    free_before=dict(internal=shutil.disk_usage(Path.home()).free,
                     external=shutil.disk_usage(guard.mount).free)
    signal.signal(signal.SIGTERM, runner.stop)
    signal.signal(signal.SIGINT, runner.stop)
    if args.operation=='copy':
        if not args.destination or args.growth_bytes<=0: p.error('copy needs destination and measured growth bytes')
        already=0
        checkpoint=args.evidence/'copy.sqlite3'
        if checkpoint.exists():
            previous=sqlite3.connect('file:'+str(checkpoint)+'?mode=ro',uri=True)
            identity=previous.execute('SELECT * FROM identity').fetchall()
            if identity!=[(str(args.source.resolve()),str(args.destination.absolute()))]:
                raise ValueError('copy checkpoint identity differs')
            already=previous.execute('SELECT coalesce(sum(size),0) FROM files').fetchone()[0]
            previous.close()
        runner.admit('copy-archive-cache',args.destination,max(0,args.growth_bytes-already),
                     basis='measured full logical bytes plus metadata headroom minus checkpointed bytes')
        links=json.loads(args.link_map.read_text()) if args.link_map else {}
        atomic(args.evidence/'copy-link-replacements.json',links)
        result = copy_tree(args.source,args.destination,args.evidence,runner,link_map=links)
    elif args.operation=='emit':
        if not all([args.copy_evidence,args.measurement,args.destination]):
            p.error('emit needs copy evidence, measurement and destination')
        result=emit_closure(args.source,args.destination,args.copy_evidence,args.measurement,args.evidence,runner)
    elif args.operation=='verify':
        if not all([args.copy_evidence,args.cache_receipts,args.source_manifest]):
            p.error('verify needs copy evidence, cache receipts and source manifest')
        result=verify_receipts(args.source,args.copy_evidence,args.cache_receipts,
                               args.source_manifest,args.evidence,runner)
    elif args.operation=='reader':
        if not args.toolchain:p.error('reader needs toolchain')
        result=compile_reader(args.source,args.toolchain,args.evidence,runner)
    elif args.operation=='native-fixture':
        if not args.toolchain:p.error('native fixture needs toolchain')
        os.environ['PATH']=str(args.toolchain/'bin')+':/opt/homebrew/bin:/usr/bin:/bin'
        os.environ['LEAN_SYSROOT']=str(args.toolchain)
        os.environ['LEAN_NUM_THREADS']='1'
        os.environ['STAGE1_TEST_ARCHIVE_NATIVE']='1'
        for key in ['ELAN_TOOLCHAIN','LEAN_PATH']:os.environ.pop(key,None)
        import sys
        if not args.native_test.startswith('ArchiveNativeFixtures'):
            p.error('native-test must select the archive native fixture class')
        result=runner.run('archive-native-fixture',[sys.executable,'-B','-m','unittest','-v',
            'stage1.test_archive.'+args.native_test],args.source)
    elif args.operation=='imports':
        if not args.toolchain or not args.reader: p.error('imports needs toolchain and reader')
        result = import_index(args.source,args.toolchain,args.reader,args.evidence,runner)
    elif args.operation=='targets':
        if not args.toolchain:p.error('targets needs toolchain')
        result=compiled_targets(args.source,args.toolchain,args.evidence,runner)
    elif args.operation=='warm-build':
        if not args.toolchain:p.error('warm-build needs toolchain')
        result=warm_build(args.source,args.toolchain,args.evidence,runner)
    else:
        result = source_measure(args.source,args.evidence,runner)
    atomic(args.evidence/f'{time.time_ns()}-{args.operation}-phase.json',dict(
        complete=True,operation=args.operation,wall_seconds=time.monotonic()-began,
        peak_rss_bytes=runner.peak*1024,free_before=free_before,
        free_after=dict(internal=shutil.disk_usage(Path.home()).free,
                        external=shutil.disk_usage(guard.mount).free),
        minimum_internal_free=guard.minimum_internal_free,
        minimum_external_free=runner.minimum_free_bytes))
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
