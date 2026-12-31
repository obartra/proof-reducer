"""One source/reference-closed proposal, one build, unchanged final gates.

Analysis is not proof evidence. The stock checker decides on the emitted project.
"""
from __future__ import annotations

from collections import defaultdict
from contextlib import closing, nullcontext
import copy
from dataclasses import asdict
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import time
import zlib

from .build_recovery import module_guards, preserve_exports
from .core import Edit, import_closure, module_plan, original_offsets, overlay
from .fastmap import classify
from .references import graph, fixed_point, closed_removals
from .runtime import atomic, sha, manifest, tree_sha, CommandFailed, BudgetExceeded


def load(path):
    with (gzip.open(path, 'rt') if str(path).endswith('.gz') else Path(path).open()) as f:
        return json.load(f)


def dump(path, value):
    with gzip.open(path, 'wt') as f:
        json.dump(value, f, sort_keys=True)


def compiled_edges(mapping, database):
    """Use every root-package compiled term, not just target-cone terms.

    An unmapped consumer remains an anchor. Generated constants inherit their
    mapped source command, so their references disappear only with that command.
    """
    records = mapping['records']
    owners = defaultdict(set)
    for r in records:
        owners[tuple(r['key'])].add(r['command_id'])
    edges = []
    with closing(sqlite3.connect(f'file:{database}?mode=ro', uri=True)) as db:
        for module in sorted({r['module'] for r in records}):
            rows = db.execute('SELECT id, edges FROM declarations WHERE owner=?', (module,))
            for name, raw in rows:
                key = tuple(json.loads(name))
                consumers = owners.get(key, {None})
                consumer = next(iter(consumers)) if len(consumers) == 1 else None
                if isinstance(raw, bytes): raw = zlib.decompress(raw)
                for dep in json.loads(raw):
                    for producer in owners.get(tuple(dep), ()):
                        if producer is not None:
                            edges.append(dict(producer=producer, consumer=consumer,
                                              module=module, kind='compiled_term', strippable=False))
    return edges


def local_compiled_edges(adapter, root, index, mapping, out):
    """Read only root-package ModuleData; imported data is not re-indexed."""
    from .stream import load_batch
    binary=adapter.compile_stream_reader(root)
    modules={r['module'] for r in index}
    external={m for r in index for m in r['imports']} - modules
    database=out/'local-compiled.sqlite'
    done=set();receipts=[]
    with closing(sqlite3.connect(database)) as db:
        db.executescript('CREATE TABLE modules(name TEXT PRIMARY KEY,indexed INTEGER,imports TEXT);'
            'CREATE TABLE declarations(id TEXT,owner TEXT,edges TEXT,kind TEXT,type_hash TEXT,PRIMARY KEY(id,owner));')
        db.executemany('INSERT INTO modules VALUES (?,0,NULL)',[(m,) for m in sorted(modules)])
        db.commit()
        while done!=modules:
            request=out/f'root-data-{len(receipts):04d}.json'
            output=request.with_suffix('.jsonl')
            atomic(request,dict(modules=sorted(modules-done),indexed=sorted(done|external)))
            receipts.append(adapter.runner.run('root-module-data',
                ['lake','env',str(binary),'stream',str(request),str(output)],root))
            with output.open() as f:
                load_batch(db,f,sorted(modules-done),lambda:adapter.runner.check(root),
                           batch_commit=getattr(adapter,'analysis_batch_commit',False))
            completed={m for m, in db.execute('SELECT name FROM modules WHERE indexed=1')}
            if not completed<=modules or completed==done:
                raise ValueError('local compiled data reader crossed its root-package boundary')
            done=completed
        expected={(r['module'],tuple(d['key'])) for r in index for d in r['declarations']}
        actual={(m,tuple(json.loads(k))) for k,m in db.execute('SELECT id,owner FROM declarations')}
        if actual!=expected:raise ValueError('root compiled records differ from the frozen baseline inventory')
    return compiled_edges(mapping,database),dict(database=str(database),receipts=receipts,
              modules=len(modules),external_data_read=False)


def candidate_ids(mapping, references, extra_edges=(), conditional=(), lines=frozenset()):
    eligible = {c['id'] for c in mapping['commands'] if c['bucket'] == 'deletable'
                and (c['records'] or c['id'] in lines) and not c['cone_keys']}
    edges = [*references['references'], *extra_edges]
    from .registrations import removable
    return removable(mapping, eligible, edges, set(conditional), lines), edges


def edits_for(mapping, ids):
    wanted = {(alias, c['start'], c['end']) for c in mapping['commands'] if c['id'] in ids
              for alias in c['aliases']}
    return [Edit(e['module'], e['start'], e['end'], tuple(tuple(k) for k in e['keys']), e['whole'])
            for e in mapping['edits'] if (e['module'], e['start'], e['end']) in wanted]


def reference_clusters(ids, edges):
    """Strongly connected reference components are indivisible restore units."""
    ids=set(ids);adj={i:set() for i in ids};reverse={i:set() for i in ids}
    for edge in edges:
        a,b=edge['consumer'],edge['producer']
        if a in ids and b in ids:adj[a].add(b);reverse[b].add(a)
    seen=set();order=[]
    for start in sorted(ids):
        stack=[(start,False)]
        while stack:
            node,finished=stack.pop()
            if finished:order.append(node);continue
            if node in seen:continue
            seen.add(node);stack.append((node,True))
            stack.extend((n,False) for n in sorted(adj[node],reverse=True) if n not in seen)
    seen=set();result=[]
    for start in reversed(order):
        if start in seen:continue
        component=set();pending=[start]
        while pending:
            node=pending.pop()
            if node in seen:continue
            seen.add(node);component.add(node);pending.extend(reverse[node]-seen)
        result.append(component)
    return result


def read_roots(adapter, root, paths, index, out):
    """Read the project's own compiled files once for the whole plan.

    The other collectors import every dependency and walk it too, which can take
    minutes with Mathlib. This changes planning only. It must list exactly the
    declarations of the checked original project. Otherwise use the old way.
    """
    from .root_analysis import collect
    try:
        data = collect(adapter, root, paths, out, targets=adapter.targets)
        listed = {(r['module'], tuple(d['key'])) for r in data.index() for d in r['declarations']}
        if listed == {(r['module'], tuple(d['key'])) for r in index for d in r['declarations']}:
            return data
        reason = 'its declarations differ from the checked original project'
    except (ValueError, CommandFailed) as error:
        reason = str(error)
    atomic(out/'root-analysis-skipped.json', dict(reason=reason))
    return None


def analyze(pipeline, baseline, out, *, root=None, index=None, known=None, fast_report=False):
    from .adapter import adapter_for, target_spec, challenge_modules, solution_modules
    from .__main__ import target_owners
    from .retained import load_retained
    out.mkdir(); (out/'evidence').mkdir()
    runner = pipeline.runner
    if known:
        root, identity, index = known
    elif root is None:
        root, identity, index, _ = load_retained(baseline, pipeline.args.target, quick=getattr(pipeline.args,'quick',False))
    else:
        identity = dict(files=manifest(root), targets=pipeline.args.target)
    targets, config = target_spec(','.join(pipeline.args.target), root)
    adapter = adapter_for(root, runner, config, targets, 'kernel')
    adapter.analysis_batch_commit = bool(getattr(pipeline.args,'analysis_batch_commit',False))
    package, paths, _, packages = adapter.discover(root)
    challenges = challenge_modules(root, config)
    root_data = None
    if index is None:
        # Analysis-only mode never fetches/builds project artifacts.
        built = {m:p for m,p in paths.items() if
                 (root/'.lake/build/lib/lean'/Path(*m.split('.')).with_suffix('.olean')).is_file()}
        if not built: raise ValueError('report --fast requires a locally compiled project; run lake build first')
        if getattr(pipeline.args, 'root_analysis', False):
            from .root_analysis import collect
            ordinary = {m:p for m,p in built.items() if m not in challenges}
            root_data = collect(adapter, root, ordinary, out,
                targets=list(dict.fromkeys([*targets, *pipeline.keep_names])))
            index = root_data.index()
            for i, challenge in enumerate(sorted(challenges.intersection(built))):
                isolated = out/f'challenge-root-analysis-{i}'
                isolated.mkdir()
                index += collect(adapter, root, {challenge:built[challenge]}, isolated, targets=[]).index()
        else:
            index = adapter.index(root, built)
    owners = target_owners(index, targets, challenges)
    from .review import keep_owners
    protected = set(keep_owners(index, pipeline.keep_names).values())
    protected.update(challenges)
    protected.update(solution_modules(root, targets) & {r['module'] for r in index})
    sources = {m:p.read_bytes() for m,p in paths.items()}
    module_edits, closure = module_plan(index, sources, owners.values(), protected)
    retained_paths={paths[m].resolve() for m in set(paths)-{e.module for e in module_edits}}
    module_edits=[e for e in module_edits if paths[e.module].resolve() not in retained_paths]
    if pipeline.review_scope or getattr(pipeline.args, 'only', None):
        module_edits = []  # Reports cover the compiled root-package scope.
    if getattr(pipeline.args,'emit_patches',None) and not set(paths)<={r['module'] for r in index}:
        raise ValueError('patch baseline must cover every root-package module; omit --baseline-from or use a full-scope baseline')
    omitted = {e.module for e in module_edits}
    live_index = [r for r in index if r['module'] not in omitted and
                  r['module'] not in challenges]
    live_paths = {r['module']:paths[r['module']] for r in live_index}
    live_sources = {m:sources[m] for m in live_paths}
    original_targets = adapter.targets
    adapter.targets = list(dict.fromkeys([*targets, *pipeline.keep_names]))
    threshold=getattr(pipeline.args,'stream_threshold',64)
    mode='import' if len(live_index)<=threshold and not pipeline.keep_names else 'stream'
    known = getattr(pipeline,'compiled_data',None)
    if root_data is None and known is not None and known.roots == set(live_paths):
        root_data = known
        for name in ('root-analysis-receipt.json','root-analysis-data.json.gz'):
            shutil.copy2(baseline/name,out/name)
    if root_data is None:
        root_data = read_roots(adapter, root, live_paths, live_index, out)
    if root_data is not None:
        mode = 'root-compiled'
        reach = root_data.cone(sorted(live_paths), adapter.targets)
        atomic(out/'root-cone.json', reach)
        receipt = dict(evidence=str(out/'root-cone.json'), evidence_sha256=sha(out/'root-cone.json'),
                       root_metadata_receipt_sha256=sha(out/'root-analysis-receipt.json'),
                       scope=reach['scope'], no_kernel_evidence=True)
    else:
        reach, receipt = adapter.cone(root, sorted(live_paths), mode)
    adapter.targets = original_targets
    mapping = classify(live_index, reach['cone'], live_sources, live_paths, root, runner=runner,
                       reference_definitions=True, private_selectors_enabled=True)
    from .categories import annotate, counts, limit_ids, validate_selection, POLICY as CATEGORY_POLICY
    # Narrower modes choose declarations by name, so they leave these lines alone.
    lines, line_edges = frozenset(), []
    if getattr(pipeline.args,'selection','extract') == 'extract' and not getattr(pipeline.args,'only',None):
        from . import leftovers
        line_edges, lines = leftovers.add(mapping, live_sources)
    annotate(mapping, live_sources)
    refs = graph(mapping, live_sources, live_paths, root, runner=runner,
                 imports={r['module']:r['imports'] for r in live_index}, generation_guard=False)
    # One parser environment replaces one elaborating inventory per file.
    # It validates proposed command spans and disambiguates local binders that
    # older .ilean formats omit, without elaborating any source command.
    from .reference_syntax import HELPER as syntax_helper,parser_scopes
    aggressive = bool(getattr(pipeline.args, 'aggressive', False))
    from .aggressive import potential, propose
    aggressive_kinds = potential(mapping, live_sources) if aggressive else {}
    wanted={c['id'] for c in mapping['commands'] if c['bucket']=='deletable'}
    wanted.update(aggressive_kinds)
    from .decorated import potential as decorated_potential, promote as promote_decorated
    decorated_ids = decorated_potential(mapping)
    wanted.update(decorated_ids)
    from . import wrappers
    wrapper_ids = wrappers.potential(mapping, live_sources)
    wanted.update(wrapper_ids)
    from . import registrations
    registrations.adopt_derived(mapping, live_sources)
    registration_ids = registrations.potential(mapping)
    wanted.update(registration_ids)
    wanted.update(e['consumer'] for e in refs['references'] if
                  e['kind']=='unresolved_lexical_reference' and e['consumer'] is not None)
    from . import mutual
    blocks, queries = mutual.requests(mapping, live_sources)
    request=out/'syntax-request.json';output=out/'syntax-output.json'
    atomic(request,dict(modules=sorted(live_paths),commands=[dict(id=c['id'],
        text=live_sources[c['module']][c['start']:c['end']].decode(),
        parser_scopes=parser_scopes(live_sources[c['module']],c['start']))
        for c in mapping['commands'] if c['id'] in wanted] + queries))
    from .native_helpers import run as run_helper
    syntax_receipt=run_helper(adapter,root,syntax_helper,lambda program:
        runner.run('parse-merged-source',['lake','env',*program,str(request),str(output)],root))
    texts={c['id']:c['text'].encode() for c in load(request)['commands']}
    syntax={r['id']:original_offsets(r,texts[r['id']]) for r in load(output)}
    outer = {q['id']: syntax.pop(q['id']) for q in queries}
    if set(syntax)!=wanted:raise ValueError('merged parser command coverage differs')
    wrapper_result = wrappers.promote(mapping, live_sources, syntax, wrapper_ids)
    compiler_attributes = promote_decorated(mapping, live_sources, syntax, decorated_ids)
    done = {c['id'] for c in mapping['commands'] if c['bucket'] == 'deletable'}
    conditional, registered = registrations.promote(mapping, live_sources, syntax, registration_ids - done)
    refs=graph(mapping,live_sources,live_paths,root,runner=runner,
        imports={r['module']:r['imports'] for r in live_index},generation_guard=False,syntax=syntax)
    if root_data is not None:
        database = root_data.root_database(out/'root-compiled.sqlite')
        extra = compiled_edges(mapping, database)
        local_receipt = dict(database=str(database), modules=len(root_data.roots),
                             external_data_read=False, root_metadata_reused=True)
    elif mode=='stream':
        database=runner.evidence/receipt['database']
        extra=compiled_edges(mapping,database)
        local_receipt=None
    else:
        extra,local_receipt=local_compiled_edges(adapter,root,live_index,mapping,out)
    extra.extend(line_edges)
    ids, edges = candidate_ids(mapping, refs, extra, conditional, lines)
    unparsed={cid for cid in ids if not syntax[cid]['parsed']}
    if unparsed:
        ids=closed_removals(ids-unparsed,ids,edges)
    only = getattr(pipeline.args, 'only', None)
    ids = limit_ids(mapping, ids, edges, only)
    ids, safe_blocks = mutual.protect(blocks, outer, ids, edges)
    from .profiles import select, group_counts
    profile = getattr(pipeline.args,'selection','extract')
    docs = (root, manifest(root), paths) if profile=='cleanup' or getattr(pipeline.args,'command',None)=='report' else None
    ids, review = select(mapping, ids, edges, profile, getattr(pipeline.args,'include',()), documentation=docs)
    ids, group_edges = mutual.bind(mapping, safe_blocks, ids, edges)
    extra.extend(group_edges)
    guards = module_guards(mapping, live_sources)
    ids = preserve_exports(ids, ids, [*edges, *group_edges], guards)
    optional = set()
    if profile == 'extract' and not only and conditional:
        # Nothing shows whether a proof uses these silently. A build can tell.
        more, _ = candidate_ids(mapping, refs, extra, (), lines)
        more = closed_removals(more - unparsed, more, edges)
        more, _ = mutual.protect(blocks, outer, more, edges)
        optional = preserve_exports(more, more, [*edges, *group_edges], guards) - ids
    by_id = {c['id']: c for c in mapping['commands']}
    for row in review:
        c = by_id[row['command_id']]
        row.update(start=c['start'], end=c['end'])
        if row['selected'] and c['id'] not in ids:
            row.update(selected=False, reason='retained block, module export or dependency')
    from .profiles import result_warning
    warning = result_warning(mapping, ids, edges, profile)
    atomic(out/'selection.json',dict(profile=profile,selection_rows=review, **warning,
           groups=group_counts(review),maintainers_choice=[r for r in review if r['reason']=="maintainer's choice"]))
    validate_selection(mapping, ids, only, module_edits)
    selected = edits_for(mapping, ids)
    aggressive_proposals = propose(mapping, live_sources, syntax, aggressive_kinds, edges, ids) if aggressive else None
    # Record all candidates, scope and artifact bindings before any source edit.
    dump(out/'mapping.json.gz', mapping)
    dump(out/'references.json.gz', refs)
    dump(out/'index.json.gz', index)
    dump(out/'compiled-edges.json.gz', extra)
    atomic(out/'identity.json', identity)
    atomic(out/'plan.json', dict(schema=1, strategy='merged', planning_only=True,
           profile=profile, include=getattr(pipeline.args,'include',[]),
           baseline=str(baseline) if baseline else None, root=str(root), package=package,
           paths={m:p.relative_to(root).as_posix() for m,p in paths.items()},
           owners=owners, challenges=sorted(challenges), config=config, packages_dir=str(packages), closure=sorted(closure),
           module_edits=[asdict(e) for e in module_edits], edits=[asdict(e) for e in selected],
           command_ids=sorted(ids), optional_ids=sorted(optional), module_guards=guards, compiled_reference_edges=len(extra),
           compiler_attributes=compiler_attributes, wrappers=wrapper_result, registrations=registered,
           only=only, category_policy=CATEGORY_POLICY,
           category_counts=counts(mapping, ids), mapped_category_counts=counts(mapping),
           category_scope='authenticated mapped source commands; counts do not inventory unmapped examples or diagnostic commands',
           cone_receipt=receipt,cone_mode=mode,local_compiled_data=local_receipt,
           metadata_errors=refs['metadata_errors'],
           source_syntax=dict(receipt=syntax_receipt,helper_sha256=sha(syntax_helper),
                             request_sha256=sha(request),output_sha256=sha(output),
                             unparsed_retained=sorted(unparsed)),
           fast_report=fast_report, baseline_identity_sha256=sha(baseline/'identity.json') if baseline else None,
           aggressive_proposals=aggressive_proposals,
           analysis_batch_commit=adapter.analysis_batch_commit,
           root_analysis=bool(root_data is not None),
           source_manifest=manifest(root)))
    atomic(out/'checkpoint.json', dict(complete=True, planning_only=True))
    return out


def check_trial_inventory(row, optional, runner, candidate, audit, restore=None):
    """Only an optional extension may roll back to a verified selection.

    A required build can also continue if `restore` finds the removed commands
    behind every rejected change. The check then runs again on the next build.
    """
    from .generated_inventory import UnexplainedChanges
    started = time.monotonic()
    row.update(passed=False, inventory_passed=False, optional=optional)
    try:
        result = audit()
        # Pure Python comparison can finish after the last subprocess check.
        runner.check(candidate)
    except BudgetExceeded as exc:
        row.update(reason=str(exc))
        raise  # Only refine_with_budget handles the local phase deadline.
    except (ValueError, CommandFailed) as exc:
        row.update(reason=f'inventory rejected: {exc}')
        if isinstance(exc, UnexplainedChanges) and restore:
            certain, unknown = restore(exc.keys)
            row.update(certain=sorted(certain), restore=sorted(certain | unknown))
        if not optional and not row.get('restore'):
            raise
        runner.check(candidate)
        return False
    finally:
        row['inventory_seconds'] = time.monotonic() - started
    row.update(passed=True, inventory_passed=True, candidate_sha256=result['candidate_sha256'])
    return True


def ensure_final_build(trials, accepted, attempt):
    """A failed probe leaves its own source on disk, even after an earlier pass."""
    if trials and trials[-1]['passed'] and trials[-1]['command_ids'] == sorted(accepted):
        return
    if not attempt(accepted):
        raise ValueError('merged final source selection failed its build')


def recover_failed_batches(groups, universe, attempt, ids_for, normalize, refine):
    """Bisect failed build groups; passing groups are never subdivided.

    `known_failed` is only the immediate parent's identical candidate selection,
    under the same frozen source plan. It is not a stored checker result.
    Selection remains provisional until the complete final gate passes.
    """
    accepted=set()
    stats=dict(avoided_identical_parent_rebuilds=0,passing_batches=0,
               refined_failed_leaves=0)
    def visit(batch, refined=False, known_failed=None):
        nonlocal accepted
        proposed=ids_for([e for group in batch for e in group])
        trial=normalize(accepted|proposed)
        if trial<=accepted:return
        if known_failed is not None and trial==known_failed:
            stats['avoided_identical_parent_rebuilds']+=1
        elif attempt(trial):
            accepted=trial;stats['passing_batches']+=1
            return
        if len(batch)>1:
            mid=len(batch)//2
            visit(batch[:mid],refined,trial)
            visit(batch[mid:],refined,trial)
        elif not refined:
            units=refine(proposed)
            if len(units)>1:
                stats['refined_failed_leaves']+=1
                visit(units,True,trial)
    # The caller has already tried the complete frozen selection and failed.
    visit(groups,known_failed=set(universe))
    # Preserve the dependency fixed point: removing later callers can release
    # earlier callees. Do not rebuild the already failed identical full set.
    visit(groups,known_failed=set(universe))
    return accepted,stats


def read_headers(runner, files, out, label):
    """Let Lean parse the import lines of these files, without loading anything."""
    request=out/f'{label}-request.json'; output=out/f'{label}-headers.json'
    names=[str(p) for p in files.values()]
    atomic(request,names)
    runner.run('parse-import-headers',['lake','env','lean','--run',
        str(Path(__file__).with_name('ImportHeaders.lean')),str(request),str(output)],out/'candidate')
    rows=load(output)
    if [r['file'] for r in rows]!=names:
        raise ValueError('import parser file coverage differs')
    return {m:original_offsets(row,files[m].read_bytes()) for m,row in zip(files,rows,strict=True)}


def compiled_file_state(folder):
    """Identity of every compiled dependency file, without reading its bytes."""
    state={}
    for parent,_,files in os.walk(folder):
        for name in files:
            if '.olean' in name:
                s=os.stat(os.path.join(parent,name))
                state[os.path.join(parent,name)]=(s.st_ino,s.st_size,s.st_mtime_ns)
    return state


def execute(pipeline, baseline, analysis, out):
    """Build the result, then check it against the checked original."""
    started = pipeline.started_result(analysis)
    try:
        if started:
            steps, out = started
        else:
            steps = candidate_steps(pipeline, baseline, analysis, out)
            next(steps)
        steps.send(load(baseline/'gate.json'))
    except StopIteration as done:
        return done.value
    raise AssertionError('the result was not finished')


def candidate_steps(pipeline, baseline, analysis, out, ahead=False):
    """Stop once before the final checks, to receive the checks of the original.

    With `ahead`, those are still running, so start what doesn't need them.
    """
    from .__main__ import clone_baseline, edit_state, report, target_owners
    from .adapter import adapter_for
    from .generated_inventory import UnexplainedChanges, check
    from .dependency_audit import unsupported_helpers
    from .dependency_helpers import discover, freeze, verify_copy, helper_lines
    from .v01 import configure_output, emitted_artifacts
    out.mkdir(); (out/'evidence').mkdir()
    runner = pipeline.runner
    plan = load(analysis/'plan.json'); mapping = load(analysis/'mapping.json.gz')
    index = load(analysis/'index.json.gz'); refs = load(analysis/'references.json.gz')
    extra = load(analysis/'compiled-edges.json.gz')
    root = Path(plan['root'])
    if sha(baseline/'identity.json') != plan['baseline_identity_sha256'] or manifest(root) != plan['source_manifest']:
        raise ValueError('merged plan baseline changed')
    paths = {m:root/p for m,p in plan['paths'].items()}
    sources = {m:p.read_bytes() for m,p in paths.items()}
    from .categories import annotate, counts, validate_selection, POLICY as CATEGORY_POLICY
    only = getattr(pipeline.args, 'only', None)
    if plan.get('only') != only:
        raise ValueError('source-command category filter differs from frozen plan')
    if only and plan.get('category_policy') != CATEGORY_POLICY:
        raise ValueError('source-command category policy differs from frozen plan')
    if plan.get('profile','extract')!=getattr(pipeline.args,'selection','extract') or plan.get('include',[])!=getattr(pipeline.args,'include',[]):
        raise ValueError('Selection profile differs from frozen plan')
    annotate(mapping, sources)
    cuts = [Edit(e['module'],e['start'],e['end'],tuple(tuple(k) for k in e['keys']),True)
            for e in plan['module_edits']]
    omitted = {e.module for e in cuts}
    modules = {r['module'] for r in index} - omitted
    from .adapter import challenge_modules
    challenges = challenge_modules(root, plan['config'])
    if sorted(challenges) != plan.get('challenges', sorted(challenges)):
        raise ValueError('Comparator isolation boundaries changed')
    modules.difference_update(challenges)
    universe = set(plan['command_ids']); edges = [*refs['references'],*extra]
    validate_selection(mapping, universe, only, cuts)
    selected = edits_for(mapping, universe)
    candidate = out/'candidate'
    # Link this run's one copy of the dependencies instead of copying it again.
    packages=root/plan['packages_dir']
    own=root.is_relative_to(pipeline.state.resolve())
    clone_baseline(root,candidate,runner,packages if packages.is_dir() else None,isolate_shared=not own)
    shared_files=compiled_file_state(packages) if own else None
    candidate_paths = {m:candidate/p.relative_to(root) for m,p in paths.items()}
    adapter = adapter_for(candidate,runner,plan['config'],pipeline.args.target,'kernel')
    adapter.kernel_batch=True
    adapter.kernel_max_workers=pipeline.args.jobs
    pipeline.use_checked_modules(adapter)
    make_library=not getattr(pipeline.args,'emit_patches',None)
    if not make_library:
        from .review import default_build_fails
        adapter.closure_build=default_build_fails(baseline)
    name=None;before=list(index)
    config_edits={}
    if make_library:
        name=configure_output(candidate,plan['owners'],out/'evidence')
        adapter.discover(candidate)
        aggregator=candidate/adapter.resolved_config.get('srcDir','.')/(name+'.lean')
        aggregator.parent.mkdir(parents=True,exist_ok=True)
        aggregator.write_text(''.join('import '+m+'\n' for m in sorted(set(plan['owners'].values()))))
        cfg=load(out/'evidence/output-config-provenance.json')
        config_edits[cfg['path']]=hashlib.sha256(cfg['after'].encode()).hexdigest()
        config_edits[aggregator.relative_to(candidate).as_posix()]=sha(aggregator)
        before.append(dict(module=name,imports=sorted(set(plan['owners'].values())),declarations=[],candidate_only=True))
    dependencies = discover(root, root/plan['packages_dir'], mapping, runner,
                            setup=load(baseline/'identity.json').get('dependency_setup'))
    trials=[]; builds=None; inventory_expected=None
    # Quick runs compare two exports when this version of Lean ships the tools for it.
    comparator = pipeline.comparator_judges
    # Leave enough wall budget for the complete final stock gate and reporting.
    reserve = pipeline.reserved_seconds(baseline)
    import_edits=[]; import_batch=None
    from .build_recovery import (behind_helpers, build_errors, import_graph, put_back_used, recover, refine_with_budget,
                                 restoration_markdown, restoration_rows)
    from .leanlean_tokens import remove_lean_comments
    removable = {*plan['command_ids'], *plan.get('optional_ids', ())}
    command_text = {c['id']: remove_lean_comments(sources[c['module']][c['start']:c['end']].decode())
                    for c in mapping['commands'] if c['id'] in removable}
    command_lines = {i: sum(bool(line.strip()) for line in text.splitlines()) for i, text in command_text.items()}
    # A patch must apply on its own, so patches keep to the proposed removals.
    optional = set() if getattr(pipeline.args,'emit_patches',None) else set(plan.get('optional_ids', ()))
    everything = universe | optional
    def normalize(ids):
        return preserve_exports(ids, everything, edges, plan.get('module_guards', ()))

    from . import empty_files
    headers, movable = {}, {}
    if not only and make_library and plan.get('profile','extract')=='extract' and not getattr(pipeline.args,'trim_imports',False):
        from .adapter import solution_modules
        fixed = {*plan['owners'].values(), *solution_modules(root, pipeline.args.target), *empty_files.roots(adapter.resolved_config),
                 *(m for r in index if r['module'] in challenges for m in r['imports'])}
        movable = {m: rows for m, rows in empty_files.candidates(mapping, modules - fixed).items()
                   if all(c['id'] in everything for c in rows)}
    if movable:
        try:
            headers = read_headers(runner, {m:root/plan['paths'][m] for m in sorted(modules)}, out, 'original-import')
        except CommandFailed as exc:
            if exc.receipt['exit_code'] < 0: raise
            headers, movable = {}, {}
        movable = {m: rows for m, rows in movable.items() if m in empty_files.simple(headers)}
    from . import line_numbers
    numbered = line_numbers.commands((plan.get('local_compiled_data') or {}).get('database'), mapping)
    numbered = [c for c in mapping['commands'] if c['id'] in numbered]
    def edits_with_files(ids):
        """Commands to cut, files left empty by that, and imports and lines to restore."""
        whole, moves = empty_files.plan(movable, ids, sources, headers, index)
        gone = {e.module for e in whole}
        lines = [Edit(m, c['start'], c['start'], (), line=True) for c in numbered if c['id'] not in ids
                 for m in c['aliases'] if m not in gone]
        return [*cuts,*whole], [e for e in edits_for(mapping,ids) if e.module not in gone], [*moves,*lines]

    latest={}
    def listed(current):
        """List what the build made. The same compiled files give the same list."""
        from .dependency_audit import compiled_key
        from .root_analysis import inventory
        separate=sorted(challenges.intersection(current))
        files=compiled_key(candidate,current)[0]
        if latest.get('files')!=files:
            latest.update(files=files,rows=inventory(adapter,candidate,current,out/f'inventory-{len(trials):02d}',separate=separate))
        return copy.deepcopy(latest['rows'])

    def attempt(ids, optional=False):
        nonlocal builds,inventory_expected
        ids = normalize(ids)
        if len(trials) >= 48: raise BudgetExceeded('merged source rebuild cap reached')
        if runner.deadline-time.monotonic() <= reserve+30:
            raise BudgetExceeded('merged final kernel gate reserve reached')
        started=time.monotonic(); row=dict(number=len(trials)+1,command_ids=sorted(ids),passed=False)
        try:
            files, commands, moves = edits_with_files(ids)
            es = [*files,*commands]
            expected = freeze(before,es,mapping,dependencies)
            atomic(out/'evidence'/f'inventory-plan-{len(trials)+1:04d}.json',expected)
            atomic(out/'checkpoint.json',dict(complete=False,phase='source-build',rebuild=len(trials)+1,
                   command_ids=sorted(ids),last_verified_result=str(baseline/'result')))
            edit_state(candidate,candidate_paths,sources,[*es,*moves,*import_edits],out/'held')
            _,current,_,_=adapter.discover(candidate)
            # Optional builds already have a tighter outer deadline. Keep its
            # name so only that deadline can end refinement normally.
            with (nullcontext() if optional else runner.phase(
                    'merged source build; final gate reserved',runner.deadline-time.monotonic()-reserve)):
                builds=adapter.build(candidate,current)
        except BudgetExceeded as exc:
            row.update(reason=str(exc), optional=optional)
            raise
        except CommandFailed as exc:
            row.update(passed=False,receipt=exc.receipt,reason=str(exc))
            places = {}
            row['errors'] = build_errors(runner.evidence, exc.receipt, candidate, plan['paths'].values(), places)
            row['failed_places'] = original_places(places, [*es,*moves,*import_edits])
            row['failed_files'] = sorted(f for f in row['errors'] if f)
            if exc.receipt['exit_code']<0:raise BudgetExceeded('source build terminated by signal; no bisection restart')
            return False
        else:
            if comparator:
                # The exports of the finished result decide. They don't need our inventory.
                row.update(passed=True, inventory_passed=None)
                inventory_expected = expected
                return True
            def audit_trial():
                verify_copy(root, candidate, expected)
                audit = check(before, listed(current), es, expected)
                if refused := unsupported_helpers(adapter, candidate, root, audit):
                    raise UnexplainedChanges({m: sorted(map(repr, keys)) for m, keys in refused.items()}, refused)
                return audit
            def restore(keys):
                return behind_helpers(keys, mapping, ids, command_lines, command_text.__getitem__,
                                      (plan.get('local_compiled_data') or {}).get('database'), created)
            if not check_trial_inventory(row, optional, runner, candidate, audit_trial, restore):
                # Without a known cause, an optional search stops.
                return False if row.get('restore') else None
            inventory_expected = expected
            return True
        finally:
            row['wall_seconds']=time.monotonic()-started;trials.append(row)
            atomic(out/'source-build-trials.json',trials)
    from . import hidden_uses
    module_of = {p: m for m, p in plan['paths'].items()}
    makers = {}
    def created(module):
        """Which command made each declaration of a module. This checks its original file again."""
        if module not in makers:
            path = plan['paths'].get(module)
            makers[module] = path and refine_with_budget(runner, trials, reserve, False, lambda: hidden_uses.created(
                adapter, root, module, root/path, [c for c in mapping['commands'] if c['path'] == path])) or {}
        return makers[module]
    def original_places(places, edits):
        """Where the errors are in the original files. An edit there moves the lines after it."""
        found = {}
        for path, rows in places.items():
            module = module_of[path]
            text = candidate_paths[module].read_bytes()
            mine = [e for e in edits if e.module == module]
            offsets = (hidden_uses.place(text, *row) for row in rows)
            found[path] = sorted({hidden_uses.original_place(sources[module], mine, o) for o in offsets if o is not None})
        return found
    asked = {}
    names = {c['id']: c['anchors'] for c in mapping['commands'] if c['id'] in everything}
    def used(row, path, ids):
        """The removals that the failing proofs in a file used without naming them."""
        ids = {i for i in ids if i in names}
        places = row.get('failed_places', {}).get(path)
        if not places or not ids:
            return []
        if path not in asked:
            started = time.monotonic()
            asked[path] = refine_with_budget(runner, trials, reserve, False,
                                             lambda: hidden_uses.ask(adapter, root, root/path)) or []
            batch_stats['asked_lean'] = [*batch_stats.get('asked_lean', ()),
                                         dict(path=path, positions=len(asked[path]), wall_seconds=time.monotonic()-started)]
        return hidden_uses.blame(places, asked[path], [c for c in mapping['commands'] if c['path'] == path], names, ids)
    accepted=set(universe);restored={}
    batch_stats=dict(avoided_identical_parent_rebuilds=0,passing_batches=0,
                     refined_failed_leaves=0)
    reasons = {}
    # Try everything at once first. If that fails, Lean can often say what to put back.
    bold = attempt(everything)
    settled = bold
    if bold:
        accepted = everything
        if optional:
            batch_stats['optional'] = dict(tried=len(optional), builds=1, removed=len(optional))
    else:
        gate = max(reserve, pipeline.baseline_seconds()) * (2 if getattr(pipeline.args, 'emit_patches', None) else 1)
        accepted, settled = put_back_used(everything, normalize, trials, lambda ids: refine_with_budget(
            runner, trials, gate, bool(getattr(pipeline.args,'trim_imports',False)), lambda: attempt(ids, optional=True)), used)
        checked = {i for t in trials for i in t.get('certain', ())}
        reasons = {i: 'Lean keeps a hidden declaration for it' if i in checked else 'a proof or other code that was put back needs it'
                   for i in universe - accepted}
        if not settled:
            accepted = normalize(accepted & universe)
    start = accepted
    if not settled and (sorted(start) == trials[-1]['command_ids'] or not attempt(start)):
        from .sweep import leaves_first
        commands = [c for c in mapping['commands'] if c['id'] in start]
        lines = {c['id']: command_lines[c['id']] for c in commands}
        owners_by_span = {(m,c['start'],c['end']):c['id'] for c in commands for m in c['aliases']}
        def ids_for(es):
            return {owners_by_span[e.module,e.start,e.end] for e in es}
        clusters = reference_clusters(start, edges)
        def split(narrowed):
            groups = leaves_first(index, edits_for(mapping, narrowed))
            return recover_failed_batches(
                groups,narrowed,attempt,ids_for,normalize,
                lambda proposed:[edits_for(mapping,c & narrowed) for c in clusters if c & proposed])
        baseline_time = pipeline.baseline_seconds()
        final_seconds = max(reserve, baseline_time)
        if getattr(pipeline.args, 'emit_patches', None):
            final_seconds *= 2  # the applied patches receive their own full gate
        # Each of these builds adds back a few removals at most.
        refine_until = []
        def refine_attempt(ids):
            if not refine_until:
                refine_until.append(time.monotonic() + max(120., .1*baseline_time))
            if time.monotonic() > refine_until[0]:
                return None
            return refine_with_budget(runner, trials, final_seconds,
                                      bool(getattr(pipeline.args,'trim_imports',False)),
                                      lambda: attempt(ids, optional=True))
        accepted, stats, unresolved = recover(
            commands, start, normalize, trials, attempt, import_graph(index, plan['paths']),
            lines, split, clusters, refine_attempt=refine_attempt)
        batch_stats.update(stats)
        reasons.update(unresolved)
        ensure_final_build(trials, accepted, attempt)
    # A check that named a removal would name it again.
    unsure = (optional | universe - start) - {i for t in trials for i in t.get('certain', ())}
    if unsure and not bold:
        from .build_recovery import try_optional
        baseline_seconds = pipeline.baseline_seconds()
        accepted, tried = try_optional(mapping['commands'], unsure, accepted, normalize, trials, attempt,
            seconds=max(300., .1*baseline_seconds), gate_seconds=max(reserve, baseline_seconds), runner=runner,
            graph=import_graph(index, plan['paths']), used=used)
        # The search after a head start only confirms it. Count the builds that found it.
        batch_stats['optional'] = dict(tried, builds=len(trials)) if settled else tried
    span = {(m,c['start'],c['end']): c['id'] for c in mapping['commands'] for m in c['aliases']}
    for e in edits_for(mapping, universe-accepted):
        restored[e] = reasons.setdefault(span[e.module,e.start,e.end], 'something else that was put back needs it')
    validate_selection(mapping, accepted, only, cuts)
    cuts, selected, import_edits = edits_with_files(accepted)
    all_edits=[*cuts,*selected]
    if getattr(pipeline.args,'trim_imports',False):
        from .import_trim import plan_batch, verify_batch
        inputs={m:candidate_paths[m].read_bytes() for m in sorted(modules)}
        headers=read_headers(runner,{m:candidate_paths[m] for m in inputs},out,'import')
        by_module=defaultdict(list)
        for edit in [*selected,*import_edits]:by_module[edit.module].append(edit)
        for m,h in headers.items():
            end=max((e['end'] for e in h['imports']),default=0)
            if (inputs[m]!=overlay(sources[m],by_module[m]) or
                    inputs[m]!=candidate_paths[m].read_bytes() or
                    any(e.start<end for e in by_module[m])):
                raise ValueError('import header input differs from frozen source plan')
        import_batch=plan_batch(headers,index,inputs)
        atomic(out/'import-plan.json',import_batch)
        lines=import_edits
        import_edits=[Edit(c['module'],c['start'],c['end'],()) for c in import_batch['cuts']]
        if plan.get('profile')=='cleanup' and not universe and not all_edits and not import_edits:
            # No output will be emitted. Keep the planning evidence separate from a gate receipt.
            atomic(out/'empty-cleanup.json',dict(imports_checked=True,
                   explicit_before=import_batch['explicit_before'],explicit_after=import_batch['explicit_after']))
            return out
        if import_edits and not attempt(accepted):
            raise ValueError('import batch failed its source build')
        import_edits=[*lines,*import_edits]
    expected_source=dict(plan['source_manifest'])
    grouped=defaultdict(list)
    for edit in [*all_edits,*import_edits]:grouped[edit.module].append(edit)
    for module,es in grouped.items():
        relative=plan['paths'][module]
        if any(e.whole for e in es):expected_source.pop(relative,None)
        else:expected_source[relative]=hashlib.sha256(overlay(sources[module],es)).hexdigest()
    expected_source.update(config_edits)
    if manifest(candidate)!=expected_source:
        raise ValueError('merged candidate source differs from the exact frozen edit/config plan')
    expected=inventory_expected
    if expected!=freeze(before,all_edits,mapping,dependencies):
        raise ValueError('final inventory plan was not frozen before its successful build')
    atomic(out/'generated-inventory-expected.json',expected)
    _,current,_,_=adapter.discover(candidate)
    artifacts=emitted_artifacts(candidate,current,out/'emitted-artifacts.json')
    if ahead and not comparator and pipeline.original_running and adapter.can_replay_ahead():
        # The result's own check can start now. Once the original is done, it runs beside the comparison instead.
        pipeline.progress('Checking the trimmed project with Lean')
        actual=listed(current)
        adapter.replay_ahead(candidate,target_owners(actual,pipeline.args.target,challenges),current)
    trusted=yield
    if hasattr(pipeline,'progress'):
        pipeline.progress('Checking the trimmed project with Lean')
    if comparator:
        from .export_statements import StatementsDiffer
        owners=dict(plan['owners'])
        try:
            gate=adapter.quick_result(candidate,owners,trusted['versions'],trusted,builds,(baseline/'evidence').resolve())
        except StatementsDiffer as exc:
            # Lean can rename more than its generated proofs. The full comparison knows how to read that.
            pipeline.progress('Comparing the whole trimmed project with the original')
            atomic(out/'export-comparison.json',dict(passed=False,reason=str(exc)))
            comparator=False
    if comparator:
        gone={e.module for e in cuts}
        keys={(e.module,k) for e in selected for k in e.keys}
        # Planned counts. A quick run doesn't list the result's compiled declarations again.
        links={r['module']:r['imports'] for r in before}
        def through(names, seen=()):
            return [x for n in names for x in (through(links[n],(*seen,n)) if n in gone and n not in seen else [n]) if x not in gone]
        actual=[dict(r,imports=through(r['imports']),declarations=[d for d in r['declarations'] if (r['module'],tuple(d['key'])) not in keys])
                for r in before if r['module'] not in gone]
        audit=dict(generated_changes=[],not_run='quick run')
    else:
        actual=listed(current)
        if import_batch is not None:verify_batch(import_batch,actual)
        verify_copy(root, candidate, expected)
        audit=check(before,actual,all_edits,expected)
        owners=target_owners(actual,pipeline.args.target,challenges)
        gate=adapter.gate(candidate,current,owners,trusted['versions'],baseline=trusted,builds=builds,inventory_audit=audit,baseline_root=root)
        gate=adapter.compare(candidate,root,owners,trusted,gate)
    verify_copy(root, candidate, expected)
    if shared_files is not None and compiled_file_state(packages)!=shared_files:
        raise ValueError('a compiled dependency changed while the result was built or checked')
    gate['dependency_helpers'] = [e for e in audit['generated_changes'] if 'dependency_module' in e]
    if manifest(candidate)!=expected_source:
        raise ValueError('merged source changed during its final gate')
    from .dependency_setup import verify as verify_setup
    setup=verify_setup(candidate,load(baseline/'identity.json'))
    if setup:gate['dependency_setup']=setup
    batch_stats.update(proposed_commands=len(universe),accepted_commands=len(accepted),
        source_rebuilds=len(trials),initial_batch_failed=not trials[0]['passed'],
        single_candidate_reference_builds=len(universe)+(not trials[0]['passed']),
        rebuild_difference_vs_single_candidate_reference=len(universe)+(not trials[0]['passed'])-len(trials),
        reference_note='Counterfactual initial failed batch plus one build per source command; not a measured timing comparison. Whole-module cuts are fixed by this declaration-batch selection.',
        acceptance='Build recovery is provisional; only this complete fresh final gate accepts the result.')
    if import_batch is not None:
        gate['import_trimming']=dict(policy=import_batch['policy'],ordered_imports_verified=True,
            explicit_before=import_batch['explicit_before'],explicit_after=import_batch['explicit_after'],
            plan_sha256=sha(out/'import-plan.json'))
    atomic(out/'batch-recovery.json',batch_stats)
    gate.update(merged_strategy=dict(source_rebuilds=len(trials),
                failure_aware_batching=batch_stats,
                generated_inventory_passed=None if comparator else True,source_plan_sha256=tree_sha(expected_source)),emitted_artifacts=dict(passed=True,before_gate=True,
                modules=len(artifacts['modules']),sha256=sha(out/'emitted-artifacts.json')))
    atomic(out/'identity.json',load(baseline/'identity.json'))
    report(out,plan['package'],index,sources,all_edits,restored,{},gate,None,[],
           closure=set(plan['closure']),module_edits=cuts,source_paths=paths,
           global_families=True,actual_index=actual)
    with (out/'REPORT.md').open('a') as stream:
        stream.writelines(line+'\n' for line in helper_lines(gate['dependency_helpers']))
    recovery_rows = restoration_rows(mapping['commands'], accepted, reasons)
    if recovery_rows:
        atomic(out/'restorations.json', recovery_rows)
        with (out/'REPORT.md').open('a') as stream:
            stream.write('\n'.join(restoration_markdown(recovery_rows)) + '\n')
    # Final record counts come from the rebuilt inventory, including generated
    # drift. Whole-package source includes the new import-only output library.
    from .sizes import size_scopes
    actual_scopes=size_scopes(actual,{m:p.read_bytes() for m,p in current.items()},
        import_closure(actual,owners.values()),[],[],source_paths=current)
    size=load(out/'size.json')
    for scope in ('closure','whole_package'):
        row=size['scopes'][scope];row['after']=actual_scopes[scope]['after']
        row['after_declaration_pass']=row['after']
        row['reductions']['declaration_pass']={k:
            row['after_module_pass'][k]-row['after'][k] if
            row['after_module_pass'][k] is not None and row['after'][k] is not None else None
            for k in ('files','lines','declarations','leanlean_tokens')}
    size['total']={k:size['scopes']['whole_package'][k] for k in ('before','after')}
    size['emission']=dict(import_only_library=name,source_files_added=int(make_library),
                          intermediate_scopes='source accounting only; one final candidate is gated')
    atomic(out/'size.json',size)
    prov=load(out/'provenance.json');prov.update(generated_inventory_audit=audit,
              source_build_trials=trials)
    atomic(out/'provenance.json',prov)
    if getattr(pipeline.args,'emit_patches',None):
        from .compiled_cache import save as save_compiled_inventory
        save_compiled_inventory(candidate,actual,out,runner)
    atomic(out/'category-summary.json',dict(policy=CATEGORY_POLICY,only=only,
           proposed=counts(mapping,universe),accepted=counts(mapping,accepted),
           scope='source commands; generated co-removals remain in the full inventory audit'))
    atomic(out/'plan.json',dict(edits=[asdict(e) for e in all_edits],strategy='merged',
           profile=plan.get('profile','extract'),
           only=only,category_policy=CATEGORY_POLICY,
           import_edits=[asdict(e) for e in import_edits],
           source_command_ids=sorted(accepted),analysis_sha256=sha(analysis/'plan.json')))
    files=manifest(candidate)
    for reserved in ('report.md','report.json'):files.pop(reserved,None)
    atomic(out/'source-manifest.json',files)
    atomic(out/'checkpoint.json',dict(complete=True,baseline_passed=True,phase='done',rebuilds=len(trials)))
    (out/'result').symlink_to('candidate',target_is_directory=True)
    return out


def write_review(pipeline, analysis, *, baseline_verified, empty_cleanup=False, empty_imports=None):
    """No source edit/rebuild/stock gate in --fast mode."""
    mapping=load(analysis/'mapping.json.gz'); plan=load(analysis/'plan.json')
    root=Path(plan['root']); ids=set(plan['command_ids']);rows=[]
    from .core import metrics
    from .categories import annotate, counts
    annotate(mapping,{c['module']:(root/c['path']).read_bytes() for c in mapping['commands']})
    for command in mapping['commands']:
        if command['id'] not in ids:continue
        raw=(root/command['path']).read_bytes()
        start,end=command['start'],command['end'];values=metrics(raw[start:end])
        rows.append(dict(module=command['module'],file=command['path'],
            line_start=raw.count(b'\n',0,start)+1,line_end=raw.count(b'\n',0,end-1)+1,
            kind=command['kind'],category=command.get('category','unknown'),
            category_reason=command.get('category_reason'),names=command['anchors'],command_id=command['id'],
            start=start,end=end,lines=values['lines'],tokens=values['leanlean_tokens'],
            status='candidate, not verified',reason='Outside target compiled cone; no surviving compiled-term or source-command reference after the deletion-set fixpoint.'))
    rows.sort(key=lambda r:(r['file'],r['line_start']))
    if manifest(root)!=plan['source_manifest']:raise ValueError('input changed during analysis')
    pipeline.runner.admit('export-merged-review',pipeline.out.parent,8_000_000,basis='Markdown and JSON analysis report')
    pipeline.out.mkdir(exist_ok=True)
    pipeline.save('done',complete=True,result=str(pipeline.out),gate_tier=None)
    pipeline.report();value=load(pipeline.state/'report.json')
    value.update(mode='report --fast' if not baseline_verified else 'report --merged',
        strategy='merged',input_edited=False,removable_declarations=rows,removable_commands=len(rows),
        declaration_count=sum(len(r['names']) for r in rows),keep=pipeline.keep_names,
        only=plan.get('only'),category_counts=counts(mapping,ids),
        analysis_batch_commit=bool(plan.get('analysis_batch_commit',False)),
        mapped_category_counts=counts(mapping),category_scope=plan.get('category_scope') or 'authenticated mapped source commands; unmapped examples and diagnostics are not inventoried',
        baseline_gate_tier='kernel' if baseline_verified else None,proposal_gate_tier=None,
        analysis_plan_sha256=sha(analysis/'plan.json'),
        analysis_scope='available compiled root-package modules',
        metadata_errors=plan['metadata_errors'],
        limitation='Candidates, not verified. Source metadata can omit elaboration dependencies. Full source build, source/unknown inventory, stock kernel replay, axiom audit and exact statements remain mandatory for trim.',
        no_project_build_or_gate=not baseline_verified,metadata_freshness='Compiled data supplied by the input; --fast does not build or certify freshness.')
    aggressive = plan.get('aggressive_proposals')
    if aggressive is not None:
        extra_rows = []
        for c in mapping['commands']:
            if c['id'] not in aggressive['command_ids']:continue
            extra_rows.append(dict(command_id=c['id'],module=c['module'],file=c['path'],
                start=c['start'],end=c['end'],names=c['anchors'],source_sha256=c['source_sha256'],
                category='public_api_removal',kind=aggressive['kinds'][str(c['id'])],
                status='proposal only, not verified or edited'))
        value.update(aggressive=True,public_api_proposals=extra_rows,aggressive_proposals=aggressive)
    from .profiles import markdown
    selection=load(analysis/'selection.json')
    value.update(selection)
    by_id={r['command_id']:r for r in selection['selection_rows']}
    for row in rows:
        info=by_id[row['command_id']]
        row.update(group=info['group'],mentions=info.get('mentions',[]))
    if empty_cleanup:
        value.update(mode='trim', empty_cleanup=True, patches=None)
        count=sum(len(r['names']) for r in selection['maintainers_choice'])
        message="No generated leftovers found."
        if empty_imports is not None:
            value['import_review']=empty_imports
            message="No generated leftovers or removable imports found."
        message+=f" {count} other unused declarations are listed for you to choose from. Use `--include` or `--profile extract`."
        value['message']=message
    atomic(pipeline.out/'report.json',value)
    text=['# Declaration candidates, not verified','',
          f'{len(rows)} command candidates. Input edited: no. Baseline kernel gate: {baseline_verified}.',
          '',value['limitation'],'',value['category_scope'],'','| Names | File | Lines | Kind | Category | Why |',
          '|---|---|---:|---|---|---|']
    for row in rows:
        text.append('| '+', '.join('`'+n.replace('|','\\|')+'`' for n in row['names'])+
                    f' | {row["file"]} | {row["line_start"]}–{row["line_end"]} | {row["kind"]} | {row["category"]} | {row["reason"]} |')
    if aggressive is not None:
        text += ['', '## Experimental public API proposals', '',
                 aggressive['limitation'], '',
                 f"{len(extra_rows)} additional command proposals; trim unsupported, no gate or cluster bisection run.", '',
                 '| Names | File | Kind | Category |', '|---|---|---|---|']
        for row in extra_rows:
            names=', '.join('`'+n.replace('|','\\|')+'`' for n in row['names'])
            text.append(f"| {names} | {row['file']} | {row['kind']} | public_api_removal |")
    if empty_cleanup:
        text[0]='# Cleanup review\n\n'+message
    text[1:1]=markdown(selection['selection_rows'],selection['profile'])
    if 'result_warning' in selection:
        print(selection['result_warning'])
        text[1:1]=['', selection['result_warning'], '']
    (pipeline.out/'report.md').write_text('\n'.join(text)+'\n')
    if empty_cleanup:
        print(message)
        return
    from .messages import display
    print(display(f'Candidates, not verified: {pipeline.out / "report.md"}'))
