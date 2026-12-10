"""Bounded archive module cuts; build/audit checkpoints are never publications."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import sqlite3
import time
import tomllib

from .archive import copy_tree
from .archive_kernel import ArchiveRunner, script, completed, STOCK_SHA
from .archive_modules import cut_graph, affected, import_edits, topological, source_info
from .adapter import AXIOMS
from .runtime import atomic, sha, copy_budget
from .volume_guard import active
from .core import metrics


def load_graph(baseline_run):
    db=sqlite3.connect('file:'+str(baseline_run/'checkpoints/measurement/imports.sqlite3')+'?mode=ro',uri=True)
    graph={m:json.loads(deps)for m,deps in db.execute("SELECT name,imports FROM modules WHERE package='root'")}
    db.close();return graph


def make_plan(project,baseline_run,classification,cohort):
    graph=load_graph(baseline_run);chosen=json.loads(cohort.read_text());removed=set(chosen['removed_modules'])
    eligible=set(json.loads((classification/'a-plan.json').read_text())['removed_modules'])
    if not removed or not removed<=eligible:raise ValueError('cohort is outside executable class A')
    db=sqlite3.connect('file:'+str(classification/'classification.sqlite3')+'?mode=ro',uri=True)
    pure={m for m,p in db.execute('SELECT module,pure FROM source')if p};db.close()
    # Archived root headers are ordinary legacy imports. Do not silently drop
    # `meta`/`all`/visibility flags while bypassing a removed bridge.
    for m in removed:
        raw=(project/'src'/Path(*m.split('.'))).with_suffix('.lean').read_bytes()
        from .leanlean_tokens import remove_lean_comments
        for line in remove_lean_comments(raw.decode()).splitlines():
            if line.strip().startswith(('public import','private import','meta import','import all ')):
                raise ValueError('unsupported removed import modifier: '+m)
    new,edited,frontiers=cut_graph(graph,removed,pure)
    users={m:set()for m in graph}
    for m,deps in graph.items():
        for dep in deps:
            if dep in users:users[dep].add(m)
    rebuild=affected(users,edited,removed)
    if sorted(rebuild)!=sorted(chosen['rebuild_modules']):raise ValueError('cohort rebuild fanout differs')
    edits={}
    for m in sorted(edited):
        raw=(project/'src'/Path(*m.split('.'))).with_suffix('.lean').read_bytes()
        after,changes=import_edits(raw,removed,frontiers)
        # Compare actual source header with the planned compiled graph; this
        # catches losing a live dependency behind a deleted import bridge.
        info=source_info(after,0)
        if not info['pure_aggregator'] or set(info['explicit_imports'])!=set(new[m]):
            # Compiled headers may contain an implicit Init import.
            if not info['pure_aggregator'] or set(info['explicit_imports'])|{'Init'}!=set(new[m])|{'Init'}:
                raise ValueError('rewritten header differs from the planned import frontier: '+m)
        edits[m]=dict(before_sha256=hashlib.sha256(raw).hexdigest(),after_sha256=hashlib.sha256(after).hexdigest(),
                      after_source=after.decode(),changes=changes)
    delta=dict(lines=0,tokens=0,bytes=0,physical_lines=0)
    for m,edit in edits.items():
        before=(project/'src'/Path(*m.split('.'))).with_suffix('.lean').read_bytes();after=edit['after_source'].encode()
        bm,am=metrics(before),metrics(after)
        delta['lines']+=am['lines']-bm['lines'];delta['tokens']+=am['leanlean_tokens']-bm['leanlean_tokens']
        delta['bytes']+=len(after)-len(before);delta['physical_lines']+=len(after.splitlines())-len(before.splitlines())
    net=dict(chosen['projected_removal'])
    for k,v in delta.items():net[k]-=v
    return dict(removed_modules=sorted(removed),edited_aggregators=sorted(edited),rebuild_modules=sorted(rebuild),
        topological_rebuild=[m for m in topological(new)if m in rebuild],edits=edits,
        rewritten_imports={m:new[m]for m in edited},projected_removal=chosen['projected_removal'],
        aggregator_delta=delta,projected_net_removal=net,
        cohort_sha256=sha(cohort),classification_sha256=sha(classification/'classification.json'),
        source_edit_policy='only aggregator import lines; inline surviving dependencies of deleted bridges')


def flatten_options(values,prefix=''):
    result={}
    for k,v in values.items():
        key=prefix+k
        if isinstance(v,dict):result.update(flatten_options(v,key+'.'))
        else:result[key]=v
    return result


def minimal_setup(project,module):
    cfg=tomllib.loads((project/'lakefile.toml').read_text());opts=flatten_options(cfg.get('leanOptions',{}))
    for lib in cfg.get('lean_lib',[]):
        globs=lib.get('globs',lib.get('roots',[lib['name']]))
        if any(module==g or g.endswith(('.+','.*'))and(module.startswith(g[:-2]+'.')or module==g[:-2])for g in globs):
            opts.update(flatten_options(lib.get('leanOptions',{})))
    return dict(name=module,package=cfg['name'],isModule=False,options=opts,
                importArts={},dynlibs=[],plugins=[])


def configure(project,toolchain):
    paths=[project/'.lake/build/lib/lean']
    packages=project/'.lake/packages'
    if packages.is_dir():paths.extend(p/'.lake/build/lib/lean'for p in packages.iterdir()if(p/'.lake/build/lib/lean').is_dir())
    paths.append(toolchain/'lib/lean')
    os.environ.update(LEAN_PATH=os.pathsep.join(map(str,paths)),LEAN_SYSROOT=str(toolchain),LEAN_NUM_THREADS='1',
                      PATH=str(toolchain/'bin')+':/opt/homebrew/bin:/usr/bin:/bin')
    os.environ.pop('ELAN_TOOLCHAIN',None)


def require_pin(project,toolchain,runner):
    if(project/'lean-toolchain').read_text().strip()!='leanprover/lean4:v4.33.1':raise ValueError('archive cut project pin differs')
    receipt=runner.run('archive-cut-compiler-version',[str(toolchain/'bin/lean'),'--version'],project)
    text=(runner.evidence/receipt['log']).read_text()
    if 'version 4.33.1,'not in text or '819816b2e0a3bf405af45ae5c7af2491d8f5bee6'not in text:
        raise ValueError('archive cut requires the exact pinned compiler')


def emit(project,destination,baseline_run,evidence,plan,runner):
    copy=evidence/'copy';copy.mkdir(exist_ok=True)
    complete=copy/'copy-progress.json'
    if not destination.exists()or not complete.exists()or not json.loads(complete.read_text()).get('complete'):
        need,basis=copy_budget(project,clone=True);runner.admit('clone-module-cut',destination,need,basis=basis)
        copy_tree(project,destination,copy,runner,clone_from=baseline_run/'checkpoints/native-copy')
    removed=set(plan['removed_modules']);reference=sqlite3.connect('file:'+str(copy/'copy.sqlite3')+'?mode=ro',uri=True)
    ledger=evidence/'pruned-copy-files.jsonl';done={}
    if ledger.exists():done={r['path']:r for r in map(json.loads,ledger.read_text().splitlines())}
    def belongs(rel):
        if rel.startswith('src/')and rel.endswith('.lean'):return rel[4:-5].replace('/','.')in removed
        for prefix in ['.lake/build/lib/lean/','.lake/build/ir/']:
            if rel.startswith(prefix):
                tail=rel[len(prefix):]
                for suffix in ['.olean','.ilean','.trace','.c','.olean.hash','.ilean.hash','.c.hash','.olean.server','.olean.private']:
                    if tail.endswith(suffix)and tail[:-len(suffix)].replace('/','.')in removed:return True
        return False
    for i,(rel,size,digest,mtime) in enumerate(reference.execute('SELECT * FROM files')):
        if i%256==0:runner.check(destination)
        if not belongs(rel):continue
        path=destination/rel
        if path.exists():
            if path.is_symlink()or not path.resolve().is_relative_to(destination.resolve())or sha(path)!=digest:
                raise ValueError('unexpected candidate deletion input: '+rel)
            if rel not in done:
                record=dict(path=rel,sha256=digest,bytes=size,reason='planned outside-cone module in generated candidate copy')
                with ledger.open('a')as f:f.write(json.dumps(record)+'\n');f.flush();os.fsync(f.fileno())
                done[rel]=record
            path.unlink()
        elif rel not in done:raise ValueError('candidate input missing before planned removal: '+rel)
    reference.close()
    for m,edit in plan['edits'].items():
        path=(destination/'src'/Path(*m.split('.'))).with_suffix('.lean')
        if path.is_symlink()or not path.resolve().is_relative_to(destination.resolve()):raise ValueError('candidate source path escapes')
        current=sha(path)
        if current==edit['after_sha256']:continue
        if current!=edit['before_sha256']:raise ValueError('candidate aggregator changed: '+m)
        runner.check(destination);pending=path.with_suffix('.lean.stage1-pending');pending.write_text(edit['after_source']);pending.replace(path)
    result=dict(complete=True,workspace=str(destination),removed_modules=plan['removed_modules'],
                projected_removal=plan['projected_removal'],accepted_savings=0,gate_passed=False,
                pruned_copy_files=len(done),plan_sha256=sha(evidence/'plan.json'))
    atomic(evidence/'emission.json',result);return result


def source_check(project,evidence,plan,runner):
    """Verify every original non-build byte against the copy manifest and plan."""
    reference=sqlite3.connect('file:'+str(evidence/'copy/copy.sqlite3')+'?mode=ro',uri=True)
    expected={rel:digest for rel,digest in reference.execute('SELECT path,sha FROM files')
              if not {'.lake','.git'}&set(Path(rel).parts)};reference.close()
    for module in plan['removed_modules']:
        del expected['src/'+module.replace('.','/')+'.lean']
    for module,edit in plan['edits'].items():
        expected['src/'+module.replace('.','/')+'.lean']=edit['after_sha256']
    observed={}
    for folder,dirs,files in os.walk(project,followlinks=False):
        dirs[:]=[d for d in dirs if d not in {'.lake','.git'}]
        parent=Path(folder)
        for name in list(dirs):
            if(parent/name).is_symlink():dirs.remove(name);files.append(name)
        for name in files:
            if len(observed)%128==0:runner.check(project)
            path=parent/name;rel=path.relative_to(project).as_posix()
            observed[rel]='symlink:'+os.readlink(path)if path.is_symlink()else sha(path)
    missing=sorted(expected.keys()-observed.keys());extra=sorted(observed.keys()-expected.keys())
    changed=sorted(k for k in expected.keys()&observed.keys()if expected[k]!=observed[k])
    result=dict(passed=not(missing or extra or changed),checked_files=len(observed),
        missing=missing,extra=extra,unplanned_changes=changed,
        removed_source_modules=plan['removed_modules'],edited_aggregators=sorted(plan['edits']),
        full_gate_passed=False,no_publication=True)
    atomic(evidence/'source-edit-audit.json',result)
    if not result['passed']:raise ValueError('unplanned candidate source/config/link change')
    return result


def build(project,toolchain,evidence,plan,runner,module_seconds=1200):
    configure(project,toolchain);require_pin(project,toolchain,runner);state=evidence/'build-progress.json'
    prior=json.loads(state.read_text())if state.exists()else dict(modules={})
    built=prior['modules'];pending=evidence/'compiler-pending';pending.mkdir(exist_ok=True)
    for m in plan['topological_rebuild']:
        runner.check(project)
        if m in built:
            if any(sha(project/rel)!=digest for rel,digest in built[m]['outputs'].items()):raise ValueError('checkpointed build changed: '+m)
            continue
        prefix=pending/str(time.time_ns());prefix.mkdir()
        setup=prefix/'module.setup.json';atomic(setup,minimal_setup(project,m))
        source=(project/'src'/Path(*m.split('.'))).with_suffix('.lean')
        cfg=tomllib.loads((project/'lakefile.toml').read_text());args=[str(toolchain/'bin/lean'),*cfg.get('moreLeanArgs',[]),
            '--root=src','--setup='+str(setup),'-o',str(prefix/'module.olean'),
            '-i',str(prefix/'module.ilean'),'-c',str(prefix/'module.c'),str(source.relative_to(project))]
        runner.space_estimates['build']=4*1024**3
        with runner.phase('single affected module',module_seconds):receipt=runner.run('build-affected-module',args,project)
        outputs={}
        for extension,subtree in [('olean','lib/lean'),('ilean','lib/lean'),('c','ir')]:
            src=prefix/('module.'+extension)
            if not src.is_file():raise ValueError('compiler omitted '+extension+' for '+m)
            dest=(project/'.lake/build'/subtree/Path(*m.split('.'))).with_suffix('.'+extension)
            if not dest.resolve().is_relative_to(project.resolve()):raise ValueError('candidate build output path escapes')
            dest.parent.mkdir(parents=True,exist_ok=True);runner.check(dest)
            with src.open('rb')as handle:os.fsync(handle.fileno())
            src.replace(dest)
            descriptor=os.open(dest.parent,os.O_RDONLY)
            try:os.fsync(descriptor)
            finally:os.close(descriptor)
            outputs[dest.relative_to(project).as_posix()]=sha(dest)
        built[m]=dict(source_sha256=sha(source),setup_sha256=sha(setup),outputs=outputs,receipt=receipt)
        atomic(state,dict(complete=len(built)==len(plan['rebuild_modules']),modules=built,source_rebuilds=len(built),full_gate_passed=False))
    return json.loads(state.read_text())


def audit_helper(evidence,runner):
    # Each helper process imports one environment and then exits. This is the
    # stock compiler's process-lifetime policy, avoiding repeated mark_mt walks
    # while interpreted extension initializers capture the imported environment.
    source=Path(__file__).with_name('Native.lean').read_text()
    old='  importModules (modules.map fun n => {module := n}) {} (loadExts := true)'
    if source.count(old)!=1:raise ValueError('native audit import template changed')
    text=source.replace(old,old.replace('{} (loadExts','{} (leakEnv := true) (loadExts'))
    digest=hashlib.sha256(text.encode()).hexdigest();path=evidence/('NativeAudit'+digest[:20]+'.lean')
    runner.admit('prepare-archive-audit-helper',evidence,1024**2,basis='unchanged native audit logic; process-lifetime imported environment')
    if path.exists():
        if sha(path)!=digest:raise ValueError('native audit helper identity changed')
    else:
        with path.open('x')as handle:handle.write(text);handle.flush();os.fsync(handle.fileno())
    return path,digest


def audit(project,baseline,toolchain,evidence,runner,step_seconds=1200,targets=None):
    targets=targets or ['riemannHypothesis','riemannZeta_eq_zero_re','LFunction_ne_zero_of_half_lt_re','LFunction_eq_zero_re','LFunction_eq_zero_re_of_isPrimitive']
    helper,helper_sha=audit_helper(evidence,runner)
    results={};configure(project,toolchain);require_pin(project,toolchain,runner)
    for label,workspace in [('baseline',baseline),('candidate',project)]:
        configure(workspace,toolchain);stamp=str(time.time_ns())+'-'+label
        request=evidence/(stamp+'-audit-request.json');output=evidence/(stamp+'-audit.json')
        atomic(request,dict(modules=['Main'],targets=targets,walk=False))
        runner.admit(label+'-target-audit',workspace,16*1024**2,basis='five target statements/axiom lists; no proof export')
        with runner.phase(label+' target audit',step_seconds):
            receipt=runner.run(label+'-target-audit',[str(toolchain/'bin/lean'),'--tstack=400000','--run',str(helper),'analyze',str(request),str(output)],workspace)
        rows={r['name']:r for r in json.loads(output.read_text())['targets']}
        if set(rows)!=set(targets)or any(set(r['axioms'])-AXIOMS for r in rows.values()):raise ValueError('missing target or forbidden axiom')
        results[label]=dict(targets=rows,receipt=receipt,sha256=sha(output))
    if any((results['baseline']['targets'][n]['type'],results['baseline']['targets'][n]['module'])!=(results['candidate']['targets'][n]['type'],results['candidate']['targets'][n]['module'])for n in targets):
        raise ValueError('exact elaborated target statement or owner changed')
    result=dict(axiom_audit='pass',exact_statement_diff='pass',results=results,helper_source_sha256=helper_sha,helper=str(helper),import_memory_policy='process lifetime',full_gate_passed=False)
    atomic(evidence/'target-gates.json',result);return result


def replay(project,toolchain,evidence,plan,runner):
    configure(project,toolchain);require_pin(project,toolchain,runner)
    if sha(toolchain/'src/lean/LeanChecker.lean')!=STOCK_SHA:raise ValueError('stock checker pin changed')
    prefix=evidence/('replay-rebuilt-'+str(time.time_ns()));source=prefix.with_suffix('.lean');output=prefix.with_suffix('.markers');stdout=prefix.with_suffix('.stdout')
    if output.exists():raise ValueError('rebuilt marker output already exists')
    source.write_text(script(plan['topological_rebuild'],marker_output=output))
    receipt=runner.run('replay-rebuilt',[str(toolchain/'bin/lean'),'--tstack=400000',str(source)],project,output=stdout)
    with output.open('rb')as handle:os.fsync(handle.fileno())
    done,incomplete=completed(output.read_text(),plan['topological_rebuild'])
    if done!=plan['topological_rebuild']or incomplete:raise ValueError('rebuilt stock replay omitted a module')
    result=dict(complete=True,checked=done,module_sha256={m:sha((project/'.lake/build/lib/lean'/Path(*m.split('.'))).with_suffix('.olean'))for m in done},
                stock_checker_source_sha256=STOCK_SHA,receipt=receipt,output=str(output),output_sha256=sha(output),
                source=str(source),source_sha256=sha(source),stdout=str(stdout),stdout_sha256=sha(stdout),script_format='v2-sidecar-markers',full_gate_passed=False)
    atomic(evidence/'rebuilt-replay.json',result);return result


def valid_replay(receipt,module,digest):
    r=json.loads(receipt.read_text())
    if r.get('stock_checker_source_sha256')!=STOCK_SHA or module not in r.get('checked',[])or r.get('module_sha256',{}).get(module)!=digest:return False
    if r.get('script_format')=='v3-chunked-rebuilt-replay':
        joined=[]
        for ref in r['chunks']:
            path=Path(ref['path'])
            if sha(path)!=ref['sha256']:return False
            child=json.loads(path.read_text());checked=child.get('checked',[])
            if not checked or child.get('script_format')=='v3-chunked-rebuilt-replay':return False
            if not valid_replay(path,checked[0],r['module_sha256'].get(checked[0])):return False
            if any(child['module_sha256'].get(m)!=r['module_sha256'].get(m)for m in checked):return False
            joined.extend(checked)
        return joined==r['checked'] and len(joined)==len(set(joined))
    output=Path(r['output']);source=Path(r.get('source',str(output.with_suffix('.lean'))))
    if sha(output)!=r['output_sha256']or sha(source)!=r['source_sha256']:return False
    modules=r.get('modules',r['checked'])
    if source.read_text()not in (script(modules),script(modules,marker_output=output)):return False
    checked,_=completed(output.read_text(),modules)
    return checked==r['checked']


def required_coverage(roots, cone, removed, rebuilt):
    roots,cone,removed,rebuilt=map(set,(roots,cone,removed,rebuilt))
    if not cone<=roots or not removed<=roots or not rebuilt<=roots or removed&rebuilt:
        raise ValueError('invalid archive replay coverage sets')
    return (cone | rebuilt)-removed


def coverage(project,baseline_run,evidence,plan,runner):
    roots=set(load_graph(baseline_run));removed=set(plan['removed_modules']);rebuilt=set(plan['rebuild_modules'])
    owner=baseline_run/'checkpoints/proof-cone/module-cone.json'
    cone=set(json.loads(owner.read_text())['used_root_modules'])
    required=required_coverage(roots,cone,removed,rebuilt)
    db=sqlite3.connect('file:'+str(baseline_run/'checkpoints/kernel/kernel.sqlite3')+'?mode=ro',uri=True)
    reused={};mismatch=[]
    for i,(module,digest,receipt) in enumerate(db.execute('SELECT module,sha,receipt FROM checked')):
        if i%128==0:runner.check(project)
        if module not in required or module in rebuilt:continue
        if sha((project/'.lake/build/lib/lean'/Path(*module.split('.'))).with_suffix('.olean'))!=digest or not valid_replay(Path(receipt),module,digest):mismatch.append(module)
        else:reused[module]=dict(sha256=digest,receipt=receipt)
    db.close();fresh={}
    if(evidence/'rebuilt-replay.json').exists():
        r=json.loads((evidence/'rebuilt-replay.json').read_text())
        for m,d in r['module_sha256'].items():
            if m not in rebuilt or sha((project/'.lake/build/lib/lean'/Path(*m.split('.'))).with_suffix('.olean'))!=d or not valid_replay(evidence/'rebuilt-replay.json',m,d):mismatch.append(m)
            else:fresh[m]=d
    missing=required-reused.keys()-fresh.keys()
    result=dict(complete=not missing and not mismatch,retained_modules=len(roots-removed),
        required_modules=len(required),owner_cone_modules=len(cone),owner_cone_sha256=sha(owner),
        coverage_policy='proof-owner-cone-plus-rebuilt-v1',reused_modules=len(reused),
        fresh_modules=len(fresh),missing_modules=len(missing),missing=sorted(missing),mismatches=mismatch,
        no_publication=True,full_gate_passed=False)
    atomic(evidence/'replay-coverage.json',result);atomic(evidence/'reused-replays.json',reused)
    return {k:v for k,v in result.items()if k!='missing'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=['plan','emit','build','audit','replay','coverage','source-check'])
    for key in ['baseline-run','source','project','classification','cohort','toolchain','out']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--seconds',type=int,default=3600);p.add_argument('--step-seconds',type=int,default=1200);args=p.parse_args(argv)
    if not 60<=args.step_seconds<=7200:p.error('step-seconds must be 60..7200')
    guard=active()
    if guard is None:raise ValueError('guarded external volume required')
    guard.check(args.out);guard.check(args.project)
    for output in [args.project.resolve(),args.out.resolve()]:
        if any(output==q.resolve()or q.resolve()in output.parents or output in q.resolve().parents for q in [args.source,args.baseline_run]):
            raise ValueError('candidate/evidence overlaps a retained baseline')
    work,evidence=args.project.resolve(),args.out.resolve()
    if work==evidence or work in evidence.parents or evidence in work.parents:raise ValueError('candidate workspace and records must be disjoint')
    lock=(Path(os.environ['STAGE1_EXTERNAL_VOLUME'])/'stage2-runs/fold-s2-1205/heavy.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    args.out.mkdir(parents=True,exist_ok=True);runner=ArchiveRunner(args.out,args.seconds);runner.rss_limit_kib=32*1024**2
    signal.signal(signal.SIGTERM,runner.stop);signal.signal(signal.SIGINT,runner.stop)
    plan=make_plan(args.source,args.baseline_run,args.classification,args.cohort);record=args.out/'plan.json'
    if record.exists()and json.loads(record.read_text())!=plan:raise ValueError('candidate plan checkpoint changed')
    atomic(record,plan)
    if args.operation=='plan':result=plan
    elif args.operation=='emit':result=emit(args.source,args.project,args.baseline_run,args.out,plan,runner)
    elif args.operation=='source-check':result=source_check(args.project,args.out,plan,runner)
    elif args.operation=='build':result=build(args.project,args.toolchain,args.out,plan,runner,args.step_seconds)
    elif args.operation=='audit':result=audit(args.project,args.source,args.toolchain,args.out,runner,args.step_seconds)
    elif args.operation=='replay':result=replay(args.project,args.toolchain,args.out,plan,runner)
    else:result=coverage(args.project,args.baseline_run,args.out,plan,runner)
    atomic(args.out/(str(time.time_ns())+'-'+args.operation+'-result.json'),dict(result=result,
        recorded_peak_rss_bytes=runner.peak*1024,minimum_internal_free=guard.minimum_internal_free,
        minimum_external_free=runner.minimum_free_bytes))
    print(json.dumps({k:v for k,v in result.items()if k not in ['missing','modules','edits']}),flush=True)


if __name__=='__main__':main()
