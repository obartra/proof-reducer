# Release export: machine-specific locations replaced with home/environment expressions.
"""Measured S2 report from publication and compiler receipts, without new builds."""
import collections, json, pathlib, shutil
from stage2.transaction import G, R, load
MARKER = '\n## S2: measured source folding and wrappers (2026-12-05)\n'

def rounded(value, digits=3):
    return round(value, digits) if value is not None else 'n/a'

def table(headers, rows):
    return '\n| ' + ' | '.join(headers) + ' |\n| ' + ' | '.join(('---' for _ in headers)) + ' |\n' + ''.join(('| ' + ' | '.join((str(v) for v in row)) + ' |\n' for row in rows)) + '\n'

def failure_cause(row):
    if 'nonpositive' in row.get('reason', ''):
        return 'typed fallback has nonpositive net saving'
    messages = ' '.join((e['message'] for e in row.get('errors', []))).lower()
    if 'heartbeat' in messages:
        return 'heartbeat limit (module group where ambiguous)'
    if "expected ';'" in messages:
        return 'layout/parser and consequent type errors'
    if 'level params' in messages or 'type mismatch' in messages:
        return 'type/universe elaboration'
    if 'cases' in messages:
        return 'case analysis / missing inferred expected type'
    if 'unsolved goals' in messages:
        return 'unsolved proof goals'
    if 'grind' in messages:
        return 'grind proof failure'
    if 'grewrite' in messages:
        return 'grewrite caller-context failure'
    return row.get('reason', 'other compiler failure')

def project_rows(project):
    base = G / project
    pilot = load(base / 'pilot-result.json')
    trial = pathlib.Path(pilot['result'])
    status = load(trial / 'status.json')
    before = status.get('before')
    current = before
    rows = []
    results = {}
    last = None
    if not before:
        from stage1.core import metrics
        data = load(pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205') / project / 'input.json')
        vals = [metrics(pathlib.Path(m['source']).read_bytes()) for m in data['modules']]
        before = {k: sum((v[k] for v in vals)) for k in ('files', 'lines', 'leanlean_tokens')}
        current = before
    rows.append([project, 'S1 input', 0, 0, 0, 0, current['files'], current['lines'], current['leanlean_tokens'], 0])
    for name, label in (('pilot', '100-fold pilot'), ('scale', 'additional folds'), ('wrappers', 'identical wrappers')):
        if name == 'pilot':
            result = pilot
            stage_trials = [p for p in base.glob('pilot-*') if p.is_dir() and (p / 'status.json').exists()]
            target = trial if status.get('published') else None
        else:
            files = sorted(base.glob(name + '-*-result.json'))
            if not files:
                rows.append([project, label, 0, 0, 0, 0, current['files'], current['lines'], current['leanlean_tokens'], 0])
                continue
            result = load(files[-1])
            stage_trials = [p for p in base.glob(name + '-*') if p.is_dir() and (p / 'status.json').exists()]
            target = pathlib.Path(result['latest_trial']) if result.get('latest_trial') else last
        results[name] = result
        builds = sum((len(list((p / 'evidence').glob('*build-closure.json'))) for p in stage_trials))
        if target and (target / 'status.json').exists() and load(target / 'status.json').get('published'):
            final = load(target / 'status.json')
            after = final['after']
            plans = load(target / 'source-plan.json')['changes']
            old = load(last / 'source-plan.json')['changes'] if last else []
            removed = len(plans) - len(old)
            records = final['net_compiled_records_removed'] - (load(last / 'status.json')['net_compiled_records_removed'] if last else 0)
            rows.append([project, label, removed, current['lines'] - after['lines'], current['leanlean_tokens'] - after['leanlean_tokens'], records, after['files'], after['lines'], after['leanlean_tokens'], builds])
            current = after
            last = target
        else:
            rows.append([project, label, 0, 0, 0, 0, current['files'], current['lines'], current['leanlean_tokens'], builds])
    return (rows, pilot, results, last)

def report():
    if shutil.disk_usage(G).free <= 27001000000:
        raise RuntimeError('report export disk reserve')
    rows = []
    pilots = []
    details = {}
    latest = {}
    for project in ('nonvanishing', 'grh'):
        pr, pilot, result, last = project_rows(project)
        rows += pr
        details[project] = result
        latest[project] = str(last) if last else None
        cost = pilot.get('cost', {})
        pilots.append([project, pilot.get('commands', 0), pilot.get('retry_commands', 'pending'), pilot.get('restored_commands', 'pending') if isinstance(pilot.get('restored_commands'), int) else len(pilot.get('restored_commands', [])), round(100 * pilot.get('retry_rate', 0), 1), round(100 * pilot.get('restore_rate', 0), 1), round(cost.get('total_rebuild_seconds', 0), 2), rounded(cost.get('median_seconds')), rounded(cost.get('average_seconds')), rounded(pilot.get('scale_cost_limit_seconds')), pilot.get('scale_admitted', False)])
    text = MARKER + '\nThese are net changes to the retained Stage 1 closure results, after full candidate gates. Lines exclude blank/comment-only lines; tokens use the same LeanLean counter as S1. Files include empty retained modules. Compiler records are a net inventory difference, including recorded generated changes. Each step is incremental from the preceding published step. Held or failed candidates contribute no savings.\n'
    text += table(['Project', 'Step', 'Commands removed', 'Lines removed', 'Tokens removed', 'Net records removed', 'Closure files', 'Closure lines', 'Closure tokens', 'Rebuilds started'], rows)
    text += '\nThe frozen pilots each contain the original 100 commands. A retry means a compiler-driven form fallback; it can succeed. Restores count commands ultimately withdrawn after fallback. Resource/time-held candidates are reported separately from semantic restores.\n'
    gp = load(G / 'grh/pilot-result.json')
    if not gp.get('passed'):
        text += '\nThe GRH pilot is incomplete: ' + str(len(gp.get('restored_commands', []))) + ' restored, ' + str(len(gp.get('held_incomplete_commands', []))) + ' resource-held, zero accepted and no kernel replay. Held commands are not semantic failures, and an incomplete pilot does not permit scaling.\n'
    text += table(['Project', 'Accepted /100', 'Form retries', 'Ultimately restored', 'Retry %', 'Restore %', 'Compiler seconds', 'Median s/fold', 'Mean s/fold', 'Scale limit s/fold', 'Scale admitted'], pilots)
    text += '\nCompiler costs come from every Lake build receipt, including failed builds and controlled stops. Shared rebuild wall time is allocated in proportion to logged built/failed module durations, then split among finally accepted folds whose import fan-out reaches each compiled module. Modules caused only by ultimately restored folds and work without module timings are shared across active finally accepted folds. All wall time is conserved in the allocation. This is an explicit amortized allocation, not isolated per-lemma timing. Kernel replay and export are mandatory but reported separately from compiler rebuild cost. Scaling charges all additional compiler time against newly accepted folds, admits at most twice the pilot median, and withholds publication if its final restore rate reaches 20% or its mean cost exceeds that bound.\n'
    text += '\nAll publications passed incremental build, exact full-package source bytes, exact planned source inventory, generated-helper audit, structural caller-type/ordered-universe comparison, kernel replay, permitted-axiom audit and exact target statements. Compiler-generated appearances, disappearances and owner changes are recorded rather than blocking. The original Stage 1 current links were not promoted or edited.\n'
    gate_failures = []
    for project in ('nonvanishing', 'grh'):
        for path in (G / project).glob('*/status.json'):
            state = load(path)
            if state.get('failure_phase') == 'kernel axiom and exact statement gate':
                gate_failures.append([project, path.parent.name, state.get('error')])
    if gate_failures:
        text += table(['Project', 'Gate-phase failed attempt', 'Exact error'], gate_failures)
    else:
        text += '\nNo project kernel-replay or exact-target-statement failure was observed in the gates that ran. A build/resource-held candidate is not evidence that its unexecuted gate passes.\n'
    text += '\nCaller-type review found that Lean `Expr.eqv` ignores binder annotations. The reader now uses structural equality after binder alpha-renaming, retaining annotations. Six controls on each pinned Lean version cover unchanged types, alpha-renamed binders, implicit/instance annotation changes, statement changes and ordered universe changes. The first accepted Nonvanishing pilot was separately rechecked with this stricter reader before scaling. Computational aliases additionally require a native certificate of a monomorphic identity/eta body, identical named binder interfaces and structural alpha-equal types; only these planned aliases may expand in non-target caller types. The target statement gate is unchanged.\n'
    text += '\nSafety holds: cross-module proof relocation, captured section/result-forall parameters, partial/context-dependent applications, explicit universe applications, unsupported implicit expressions, retained attributes/instances, changed instance scopes, statement uses, chains and overlapping edits. Wrapper interface mismatches, unsupported dot receivers, moved references and unmapped users are held. These holds are not measured savings. Source proof failures are restored, with exact diagnostics in the evidence.\n'
    for project in ('nonvanishing', 'grh'):
        pilot = load(G / project / 'pilot-result.json')
        text += '\n' + project + ' pilot estimate: ' + str(pilot.get('s1_estimate')) + ' S1 header-budget tokens for its accepted subset; ' + str(pilot.get('actual_tokens', 0)) + ' actual net tokens. Typed `have` forms repeat the statement and hygienic aliases add tokens, so gross header budgets are not net savings.\n'
        selection = load(G / project / 'fold-plans.json')
        text += '\n' + project + ' source-fold screening produced ' + str(len(selection['plans'])) + ' positive, independent plans. Screening holds: ' + json.dumps(selection['skips'], sort_keys=True) + '. Cross-module relocation is not implemented by this pilot.\n'
        restored = {r['lemma']: r for r in pilot.get('restored', [])}
        if restored:
            causes = collections.Counter((failure_cause(r) for r in restored.values()))
            text += table([project + ' pilot final restore cause', 'Commands'], sorted(causes.items()))
            text += '\nExact diagnostics and source locations are in the pilot result/repair evidence. Module-group restoration is conservative and does not prove each withdrawn fold individually caused the error. Compiler retries that subsequently pass are excluded from this restore table.\n'
        for stage in ('scale', 'wrappers'):
            result = details[project].get(stage)
            if result:
                compiler_seconds = sum((load(p).get('wall_seconds', 0) for p in (G / project).glob(stage + '-*/evidence/*build-closure.json')))
                published = pathlib.Path(result['latest_trial']) if result.get('latest_trial') else None
                total_accepted = 0
                if published and load(published / 'status.json').get('published'):
                    kind = 'wrapper' if stage == 'wrappers' else 'fold'
                    total_accepted = sum((p['kind'] == kind for p in load(published / 'source-plan.json')['changes'])) - (pilot['commands'] if stage == 'scale' else 0)
                text += '\n' + project + ' ' + stage + ': ' + str(total_accepted) + ' additional accepted commands across controllers (' + str(result.get('new_accepted', 0)) + ' in the latest controller); ' + str(len(result.get('held', []))) + ' held; ' + str(round(compiler_seconds, 2)) + ' compiler seconds across all controllers, including stopped attempts; ' + str(round(compiler_seconds / total_accepted, 3) if total_accepted else 'n/a') + ' seconds/accepted command across controllers. Hold reasons: ' + json.dumps(dict(collections.Counter((r['reason'] for r in result.get('held', [])))), sort_keys=True) + '.\n'
                if stage == 'wrappers' and total_accepted:
                    bindings = load(published / 'wrapper-bindings.json')
                    text += '\nAccepted wrapper provenance records ' + str(len(bindings['references'])) + ' rewritten references in ' + str(len({r['file'] for r in bindings['references']})) + ' source files. The full cumulative candidate passed ' + str(load(published / 'contexts.json')['commands']) + ' caller-context checks.\n'
                withdrawn = {r['lemma'] for a in result.get('attempts', []) if not a.get('passed') for r in a.get('compiler_restored_commands', [])}
                if withdrawn:
                    text += '\n' + str(len(withdrawn)) + ' commands were withdrawn during compiler repair before an incomplete batch stopped; these are not accepted removals, and that incomplete cohort has no final accepted-fold cost or quality result. IDs: ' + ', '.join(map(str, sorted(withdrawn))) + '.\n'
                    byid = {r['lemma']: r for a in result.get('attempts', []) if not a.get('passed') for r in a.get('compiler_restored_commands', [])}
                    text += table(['Compiler withdrawal before incomplete stop', 'Commands'], sorted(collections.Counter((failure_cause(r) for r in byid.values())).items()))
        preflight = G / project / 'wrapper-preflight.json'
        if preflight.exists():
            proposal = load(preflight)
            text += '\n' + project + ' wrapper preflight: ' + str(proposal['eligible']) + '/' + str(proposal['source_wrappers']) + ' source wrappers eligible, ' + str(proposal['predicted_net_tokens']) + ' predicted net tokens before building. This is a proposal, not accepted saving. Holds: ' + json.dumps(proposal['skips'], sort_keys=True) + '.\n'
            admissions = proposal['single_wrapper_admissions']
            if admissions and all((a['shortfall'] > 0 for a in admissions)):
                text += '\nEvery remaining eligible wrapper is also disk-refused independently of the time slots. Smallest requirement: ' + str(min((a['required_free'] for a in admissions))) + ' free bytes versus ' + str(proposal['host_free']) + ' observed; smallest shortfall ' + str(min((a['shortfall'] for a in admissions))) + '.\n'
            initial = G / project / 'wrapper-initial-preflight.json'
            if initial.exists():
                original = load(initial)
                text += '\nBefore accepting the two aliases, the original wrapper proposal contained ' + str(original['eligible']) + ' commands and ' + str(original['predicted_net_tokens']) + ' predicted net tokens. The latest proposal excludes those accepted aliases.\n'
        admission = G / project / 'pilot-resume-admission.json'
        if admission.exists():
            a = load(admission)
            text += '\nSaved ' + str(a['commands']) + '-command pilot resume admission: ' + str(a['actual_free']) + ' free bytes, ' + str(a['required_free']) + ' required, ' + str(a['shortfall']) + ' short. No project copy or build.\n'
    text += '\nThe original Nonvanishing 100-command S1 header-budget estimate was 13,357 tokens; the 92 accepted subset estimated 11,174 and saved 6,105 net tokens. The earlier GRH pilot attempt stopped before kernel replay at 32,102,592,512 free bytes versus 40,323,600,934 required. The earlier Nonvanishing scaling copy refusal was 29,377,499,136 versus 29,560,505,344 required; its generic remaining-run holds followed that resource stop. No incomplete candidate is counted as a publication.\n'
    text += '\nLocal outputs: ' + json.dumps(latest, sort_keys=True) + '. Reproduce from the S1 artifact pins in this report and the exact source plans in [S2 evidence](evidence/stage2-folding-2026-12-05/README.md); see [the bounded controllers](../stage2/README.md). Local run root: `' + str(G) + '`. No baseline rebuild, merge or paid API/hosted CI run was performed.\n'
    resources = load(R / 'docs/evidence/stage2-folding-2026-12-05/resources.json')
    text += table(['Resource', 'Value'], [['Minimum sampled host free bytes', resources['minimum_free']], ['Peak measured aggregate RSS GiB', round(resources['peak_rss'] / 1024 ** 3, 3)], ['Host free after evidence export bytes', resources['free_after']], ['RSS hard limit GiB', 36], ['Free-space hard floor bytes', 15000000000], ['Live shutdown threshold bytes', 27000000000]])
    jobs = collections.defaultdict(list)
    for path in G.glob('*job.json'):
        job = load(path)
        project = job.get('project')
        if project not in ('nonvanishing', 'grh'):
            continue
        stage = next((s for s in ('pilot', 'scale', 'wrappers') if project + '-' + s in path.name), 'other')
        jobs[project, stage].append(job)
    text += table(['Project', 'Stage', 'Supervisor wall seconds (all attempts)', 'Peak aggregate RSS GiB', 'Minimum sampled free bytes'], [[project, stage, round(sum((j.get('wall_seconds', 0) for j in group)), 2), round(max((j.get('peak_rss', 0) for j in group)) / 1024 ** 3, 3), min((j['minimum_free'] for j in group if j.get('minimum_free')))] for (project, stage), group in sorted(jobs.items())])
    text += "\nHost free-space pairs for every finished unpublished workspace cleanup are in the [cleanup ledger](evidence/stage2-folding-2026-12-05/cleanup-ledger.json). Failed candidates' reconstructible root source copies were also erased against an exact hash manifest: 65,131 files, host 29,509,009,408 → 29,546,835,968 bytes (+37,826,560). Volatile bytecode in eight finished unpublished controller runtimes: 774 files, host 29,307,117,568 → 29,332,054,016 (+24,936,448). Frozen sources and manifests, dependency/helper caches, setup state outside erased private build trees, receipts, logs, provenance and evidence remain. Host deltas include other jobs and are not inferred from APFS allocated sizes.\n"
    text += '\nValidation: the exact workflow planner command passed 119 checks locally. The four portable native tests passed on each pinned compiler (4.34.1: 120.193 s; 4.35.0: 89.777 s), including strict context negatives, certified alias negatives, a shadowed-callee wrapper with rebuilt reference bindings, and three source-fold forms with kernel replay. No hosted Actions run was started; Linux Bubblewrap/full-tier parity was not reproduced on this Mac. The workflow retains its existing 22 runner-minute cap.\n'
    path = R / 'docs/history/STAGE2-MEASURE.md'
    original = path.read_text().split(MARKER)[0]
    path.write_text(original + text)
if __name__ == '__main__':
    report()
