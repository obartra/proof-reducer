"""Maintainer review output; source protection and gated patches reuse Stage 1."""
from __future__ import annotations
from collections import defaultdict
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
from .runtime import atomic, manifest, sha


# Repeated lines can make heuristic diffs invent additions for pure deletions.
PATCH_DIFF = ("--no-ext-diff", "--no-textconv", "--diff-algorithm=minimal",
              "--no-indent-heuristic", "--binary")


def destination_parent(path):
    """Admission must work before an output directory exists on every platform."""
    parent=Path(path).parent
    while not parent.exists():parent=parent.parent
    return parent


def admit_destination(runner,step,path,need,*,basis):
    return runner.admit(step,destination_parent(path),need,basis=basis)


def read_keep(path):
    if path is None:
        return []
    names=[]
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        name=line.split('#',1)[0].strip()
        if not name:continue
        if any(c.isspace() for c in name) or '\x00' in name:
            raise ValueError('--keep requires one fully qualified declaration name per line')
        names.append(name.removeprefix('_root_.'))
    return sorted(set(names))


def environment_keep():
    path=os.getenv('PROOF_REDUCER_KEEP_FILE')
    names=json.loads(Path(path).read_text()) if path else []
    if not isinstance(names,list) or any(not isinstance(n,str) or not n for n in names):
        raise ValueError('invalid frozen keep policy')
    return names


def keep_owners(index,names):
    if not names:return {}
    owners={}
    for row in index:
        for declaration in row['declarations']:
            name=declaration['name']
            if name in names:
                owners[name]=declaration.get('canonical_module',row['module'])
    missing=set(names)-owners.keys()
    if missing:raise ValueError('--keep declaration not found: '+', '.join(sorted(missing)))
    return owners


def load_gzip(path):
    with gzip.open(path,'rt') as stream:return json.load(stream)


def review_rows(mapping,ref,sources):
    from .reference_relax import relax
    from .categories import annotate
    annotate(mapping,sources)
    ref,selected,audit=relax(ref,mapping,[],all_relaxed_a=True)
    commands={c['id']:c for c in mapping['commands']}
    result=[]
    for row in ref['commands']:
        if row['command_id'] not in selected:continue
        command=commands[row['command_id']];source=sources[row['module']]
        start=source[:row['start']].count(b'\n')+1
        end=source[:max(row['start'],row['end']-1)].count(b'\n')+1
        result.append(dict(file=row['path'],line_start=start,line_end=end,
            kind=command['kind'],category=command.get('category','unknown'),
            category_reason=command.get('category_reason'),names=row['names'],module=row['module'],
            command_id=row['command_id'],lines=row['lines'],tokens=row['leanlean_tokens'],
            reason='No target reaches this command in the compiled cone; no surviving source-command reference after the deletion-set fixpoint.',
            status='candidate; requires patched-project build and kernel gate'))
    return sorted(result,key=lambda r:(r['file'],r['line_start'])),audit


def write_review(pipeline,baseline,classification,refs):
    mapping=load_gzip(classification/'classification.json.gz')
    ref=load_gzip(refs/'references.json.gz')
    root=(baseline/'work').resolve()
    paths={c['module']:root/c['path'] for c in mapping['commands']}
    rows,audit=review_rows(mapping,ref,{m:p.read_bytes() for m,p in paths.items()})
    from .runtime import tree_sha
    if tree_sha(manifest(Path(pipeline.checkpoint['source']),allow_internal_file_links=True))!=pipeline.checkpoint['source_manifest_sha256']:
        raise ValueError('Input changed during report')
    admit_destination(pipeline.runner,'export-declaration-review',pipeline.out,8_000_000,basis='Markdown and JSON review receipts')
    pipeline.out.mkdir(exist_ok=True)
    pipeline.save('done',complete=True,result=str(pipeline.out),gate_tier=None)
    from .storage import finished_scratch
    finished_scratch(pipeline.state,erase=getattr(pipeline.args,'erase_finished_scratch',False))
    pipeline.report()
    value=json.loads((pipeline.state/'report.json').read_text())
    value.update(mode='report',input_edited=False,input_commit=pipeline.checkpoint.get('input_commit'),
                 removable_declarations=rows,removable_commands=len(rows),
                 declaration_count=sum(len(r['names']) for r in rows),
                 keep=pipeline.keep_names,baseline_gate_tier='kernel',proposal_gate_tier=None,
                 generated_family_classification=audit,
                 limitation='Source reference data can omit namespace opens and elaboration dependencies. Candidates are not verified removals; only gated patches are verified.')
    from .categories import counts
    value.update(category_counts=counts(mapping,[r['command_id']for r in rows]),
                 mapped_category_counts=counts(mapping),
                 category_scope='authenticated mapped source commands; unmapped examples and diagnostics are not inventoried')
    from .profiles import select, group_counts, mentions, markdown
    _, review=select(mapping,{r['command_id'] for r in rows},[],'extract')
    mentions(root,manifest(root),review,paths)
    by_id={r['command_id']:r for r in review}
    for row in rows:
        info=by_id[row['command_id']]
        row.update(group=info['group'],mentions=info.get('mentions',[]))
    value.update(profile='extract',selection_rows=review,groups=group_counts(review),maintainers_choice=[])
    from .profiles import result_warning
    value.update(result_warning(mapping, set(by_id), ref['references'], 'extract'))
    atomic(pipeline.out/'report.json',value)
    text=['# Declaration review','',f'Input commit: `{value["input_commit"] or "uncommitted input"}`.',
          f'{len(rows)} removable-command candidates. Input edited: no. Baseline: kernel tier.',
          '',value['limitation'],'',
          '| Declaration(s) | File | Lines | Kind | Category | Why removable |',
          '|---|---|---:|---|---|---|']
    for r in rows:
        text.append('| '+', '.join('`'+n.replace('|','\\|')+'`' for n in r['names'])+
                    f' | {r["file"]} | {r["line_start"]}–{r["line_end"]} | {r["kind"]} | {r["category"]} | {r["reason"]} |')
    text[1:1]=markdown(review,'extract')
    if 'result_warning' in value:
        print(value['result_warning'])
        text[1:1]=['', value['result_warning'], '']
    (pipeline.out/'report.md').write_text('\n'.join(text)+'\n')
    print(f'Declaration review: {pipeline.out / "report.md"} (candidates; input unchanged)')


def validate_patch_input(source):
    env=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
    def git(*args):
        run=subprocess.run(['git',*args],cwd=source,env=env,capture_output=True,text=True)
        if run.returncode:raise ValueError('--emit-patches requires a clean committed Git input: '+run.stderr.strip())
        return run.stdout.strip()
    top=Path(git('rev-parse','--show-toplevel')).resolve()
    prefix=source.resolve().relative_to(top).as_posix()
    prefix='' if prefix=='.' else prefix+'/'
    if git('status','--porcelain','--untracked-files=all','--',str(source)):
        raise ValueError('--emit-patches requires a clean committed input project')
    return top,prefix,git('rev-parse','HEAD')


def default_build_fails(baseline):
    """Whether plain `lake build` fails on the original project too."""
    return (Path(baseline)/'evidence/default-build.json').is_file()


def emit_patches(pipeline,source,baseline,final,out):
    from .__main__ import clone_baseline, target_owners
    from .adapter import adapter_for,target_spec
    top,prefix,commit=validate_patch_input(source)
    destination=pipeline.args.emit_patches
    for protected in (source.resolve(),pipeline.out.resolve(),pipeline.state.resolve()):
        if destination==protected or destination.is_relative_to(protected) or protected.is_relative_to(destination):
            raise ValueError('--emit-patches must be disjoint from input, output and run state')
    pipeline.runner.check(destination_parent(destination))
    if destination.exists() or destination.is_symlink():
        raise ValueError('patch destination must not exist; existing evidence is preserved')
    before=(baseline/'work').resolve();after=(final/'result').resolve()
    original=manifest(source,allow_internal_file_links=True);left=manifest(before);right=manifest(after)
    # Packaging keeps the input Lake configuration; no dependency-lock rewrite is
    # silently included in an outreach patch.
    changed=[name for name in sorted(left.keys()|right.keys()) if left.get(name)!=right.get(name)]
    if any(not name.endswith('.lean') or name.startswith('.lake/') for name in changed):
        raise ValueError('patch source plan contains a non-Lean change')
    if any(original.get(name)!=left.get(name) for name in original.keys()|left.keys()
           if not (name=='lake-manifest.json' and name not in original)):
        raise ValueError('baseline dependency resolution changed input files; commit a lockfile before emitting patches')
    out.mkdir();(out/'evidence').mkdir()
    candidate=out/'candidate'
    targets,config=target_spec(','.join(pipeline.args.target),before)
    adapter=adapter_for(before,pipeline.runner,config,targets,'kernel')
    _,_,_,packages=adapter.discover(before)
    # Reuse the already built final workspace. The actual patch bytes are still
    # reversed/applied below, source-equality checked, built and fully gated.
    # Matching Lake content hashes avoid elaborating the same source twice.
    clone_baseline(after,candidate,pipeline.runner,after/packages,isolate_shared=True)
    # A private Git index produces standard quoting, EOF markers and binary-safe
    # patches. The input repository's index and objects are never written.
    env_names={k:os.environ.get(k) for k in ('GIT_AUTHOR_NAME','GIT_AUTHOR_EMAIL','GIT_COMMITTER_NAME','GIT_COMMITTER_EMAIL')}
    os.environ.update(GIT_AUTHOR_NAME='Proof Reducer',GIT_AUTHOR_EMAIL='',
                      GIT_COMMITTER_NAME='Proof Reducer',GIT_COMMITTER_EMAIL='')
    def git(label,*args,cwd=candidate,output=None):
        return pipeline.runner.run(label,['git',*args],cwd,output=output)
    try:
        git('patch-init','init','--quiet')
        for name in changed:
            path=candidate/name
            if name in left:
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes((before/name).read_bytes())
            elif path.exists():path.unlink()
        # Stage exactly the source manifest, including normally ignored sources.
        for i in range(0,len(left),200):git('patch-add','add','--force','--',*list(left)[i:i+200])
        git('patch-baseline','-c','core.hooksPath=/dev/null','commit','--allow-empty','--quiet','-m','Input source snapshot')
        for name in changed:
            path=candidate/name
            if name in right:path.write_bytes((after/name).read_bytes())
            else:path.unlink()
        groups=defaultdict(list)
        for name in changed:groups[Path(prefix+name).parent.as_posix()].append(name)
        admit_destination(pipeline.runner,'export-patch-series',destination,
            sum((before/name).stat().st_size for name in changed if (before/name).is_file())*2+8_000_000,
            basis='patch text plus sealed summary')
        staging=out/'series';staging.mkdir()
        series=[]
        for number,(directory,names) in enumerate(sorted(groups.items()),1):
            filename=f'{number:04d}-'+('root' if directory=='.' else directory.replace('/','-'))+'.patch'
            path=staging/filename
            git('patch-diff','-c','diff.external=','diff',*PATCH_DIFF,
                '--src-prefix=a/'+prefix,'--dst-prefix=b/'+prefix,'--',*names,output=path)
            git('patch-check-input','apply','--check',str(path),cwd=top)
            series.append(dict(file=filename,directory=directory,paths=[prefix+n for n in names],sha256=sha(path)))
        # Exercise the actual patch bytes, then gate this fully patched input.
        git('patch-reset','restore','--worktree','--','.')
        for row in series:git('patch-apply','apply',f'-p{1+len(Path(prefix).parts)}',str(staging/row['file']))
        if manifest(candidate)!=right:raise ValueError('Applied patches differ from the gated source plan')
        adapter=adapter_for(candidate,pipeline.runner,config,targets,'kernel')
        adapter.kernel_batch=getattr(pipeline.args,'merged',False)
        adapter.kernel_max_workers=pipeline.args.jobs
        pipeline.use_checked_modules(adapter)
        _,paths,_,_=adapter.discover(candidate)
        adapter.closure_build=default_build_fails(baseline)
        builds=adapter.build(candidate,paths)
        from .v01 import emitted_artifacts
        emitted_artifacts(candidate,paths,out/'emitted-artifacts.json')
        from .compiled_cache import load as cached_inventory
        cached=cached_inventory(candidate,after,final,pipeline.runner)
        index=cached if cached is not None else adapter.index(candidate,paths)
        # Recompiling the actual patches must preserve source anchors and unknown
        # inventory exactly; generated-family differences are recorded by PR G.
        from .fastmap import classify
        from .generated_inventory import prepare,check
        original_adapter=adapter_for(after,pipeline.runner,config,targets,'kernel')
        _,original_paths,_,_=original_adapter.discover(after)
        original_index=cached if cached is not None else original_adapter.index(after,original_paths)
        mapping=classify(original_index,set(),{m:p.read_bytes() for m,p in original_paths.items()},original_paths,after,runner=pipeline.runner)
        audit=check(original_index,index,[],prepare(original_index,[],mapping))
        atomic(out/'provenance.json',{'generated_inventory_audit':audit,
            'native_inventory_cache_reused':cached is not None,
            'native_inventory_cache_policy':'Byte-identical source and root/dependency compiled artifacts; no gate is skipped',
            'source_plan':'exact patch bytes reproduce the gated Stage 1 result'})
        from .adapter import challenge_modules
        owners=target_owners(index,targets,challenge_modules(candidate, config))
        trusted=json.loads((final/'gate.json').read_text())
        gate=adapter.gate(candidate,paths,owners,trusted['versions'],baseline=trusted,builds=builds,inventory_audit=audit)
        # This inventory certificate compares the already gated final project
        # with its byte-identical patched copy. The original source was checked
        # by the final gate; pairing its different helper inventory here would
        # request generated declarations from the wrong compiled environment.
        gate=adapter.compare(candidate,after,owners,trusted,gate)
        from .dependency_setup import verify as verify_setup
        setup=verify_setup(candidate,json.loads((baseline/'identity.json').read_text()))
        if setup:gate['dependency_setup']=setup
        if not gate.get('passed') or gate.get('tier')!='kernel':raise ValueError('Patched input failed the mandatory kernel gate')
        atomic(out/'gate.json',gate)
        summary=dict(schema=1,profile=getattr(pipeline.args,'selection','extract'),input_commit=commit,patches=series,patch_count=len(series),
                     gate_tier='kernel',gate_path=str(out/'gate.json'),gate_sha256=sha(out/'gate.json'),
                     input_edited=False,scope='Declaration passes on the original project; module extraction is disabled for reviewable patches.',
                     source_manifest=right,source_plan_sha256=sha(final/'plan.json'))
        if 'import_trimming' in trusted:
            summary['import_trimming']=trusted['import_trimming']
            summary['scope']='Declaration and redundant import deletions on the original project. Module extraction is disabled.'
        if default_build_fails(baseline):
            summary['scope']+=" Plain `lake build` fails on the original project, so every module was built by name instead."
        atomic(staging/'summary.json',summary);atomic(out/'patch-summary.json',summary)
        (staging/'series').write_text(''.join(r['file']+'\n' for r in series))
        (staging/'summary.md').write_text(f'# Verified patch series ({summary["profile"]})\n\nInput: `{commit}`. {len(series)} patches, one per directory. Each applies independently to the input commit; the complete series passed the kernel tier.\n\n'+summary['scope']+'\n')
        (out/'result').symlink_to('candidate',target_is_directory=True)
    finally:
        for key,value in env_names.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    return out
