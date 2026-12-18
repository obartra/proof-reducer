# Release export: machine-specific locations replaced with home/environment expressions.
"""Bounded warm-workspace transactions for source transforms; no baseline build."""
import collections, fcntl, gzip, hashlib, json, os, pathlib, shutil, signal, sys, time
from dataclasses import asdict
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
from stage1.runtime import Runner, BudgetExceeded, CommandFailed, atomic, manifest, sha, copy_budget
from stage1.sweep import SweepRunner
from stage1.core import Edit, metrics
from stage1.adapter import adapter_for
from stage1.__main__ import clone_baseline, cleanup_candidate
from stage1.reference_batches import BatchPlanner
from stage1.generated_inventory import prepare as inventory_plan, check as inventory_check
from stage2.folding import render
from stage2.scheduling import run_deadline, pipeline, reserves, build_after_preparation
from stage2.paths import G, M, load, relocate, volume_policy

def compiler_failure(row):
    return row.get('failure_type') == 'CommandFailed' and row.get('failure_phase') == 'build'

def resource_changes(plans, seed):
    current = {p['lemma']: p for p in plans}
    return [p for i, p in current.items() if seed.get(i) != p] + [p for i, p in seed.items() if current.get(i) != p]

class WrapperBindingError(ValueError):
    """The rewritten callee did not bind at its exact inserted source span."""

def environment(root, version):
    tool = pathlib.Path(__import__('os').environ.get('PROOF_REDUCER_TOOLCHAINS', str(__import__('pathlib').Path.home()) + '/proof-reducer/work')) / ('lean-' + version + '-darwin_aarch64')
    os.environ.update(PATH=str(tool / 'bin') + ':/opt/homebrew/bin:/usr/bin:/bin', LEAN_SYSROOT=str(tool), LEAN_NUM_THREADS='2', GIT_CONFIG_GLOBAL='/dev/null')
    os.environ.pop('ELAN_TOOLCHAIN', None)
    os.environ['LEAN_PATH'] = ':'.join([str(root / '.lake/build/lib/lean'), *[str(p) for p in sorted((root / '.lake/packages').glob('*/.lake/build/lib/lean'))], str(tool / 'lib/lean')])
    return tool

class Transaction:

    def __init__(self, project):
        policy = volume_policy()
        if policy:
            policy.check(G)
        self.project = project
        self.base = G / project
        self.data = load(M / project / 'input.json')
        self.analysis = load(M / project / 'intermediate.json')
        self.ds = self.analysis['commands']
        self.original = pathlib.Path(self.data['root'])
        self.current_run = pathlib.Path(self.data['run'])
        self.version = '4.35.0' if project == 'grh' else '4.34.1'
        self.sources = {m['source'][len(str(self.original)) + 1:]: pathlib.Path(m['source']).read_bytes() for m in self.data['modules']}
        self.paths = {m['module']: self.original / pathlib.Path(m['source']).relative_to(self.original) for m in self.data['modules']}
        self.index = [dict(module=m['module'], imports=m['imports']) for m in self.data['modules']]
        self.gate = load(self.current_run / 'gate.json')
        self.targets = list(self.gate['statements'])
        self.owners = {n: r['module'] for n, r in self.gate['statements'].items()}
        self.seed_root = self.original
        self.accepted = []
        self.history = load(self.base / 'history.json') if (self.base / 'history.json').exists() else []
        self.last_result = self.base / self.history[-1]['label'] if self.history else None
        self.evidence = self.base / 'gate-preparation'
        self.evidence.mkdir(exist_ok=True)
        self.runner = SweepRunner(self.evidence, min(8 * 3600, max(1, run_deadline() - time.time())), minimum_free=15000000000)
        signal.signal(signal.SIGTERM, self.runner.stop)
        self.tool = environment(self.original, self.version)
        self.reader = R / 'runtime-bin' / ('reader-' + self.version)
        if not self.reader.exists():
            self.reader = G / ('cache-' + self.version) / 'reader'
        from stage2.prepare import snapshot
        self.before_snapshot = snapshot(self.original)
        atomic(self.base / 'retained-before-state.json', self.before_snapshot)
        if load(self.base / 'proposals.json')['root'] != str(self.original):
            raise ValueError('retained input changed')
        for m in self.data['modules']:
            if sha(pathlib.Path(m['source'])) != m['source_sha256'] or sha(pathlib.Path(m['ilean'])) != m['ilean_sha256']:
                raise ValueError('S1 input artifact changed')
        with gzip.open(R / 'docs/evidence/stage2-measure-2026-12-05' / (project + '-artifact-bindings.json.gz'), 'rt') as f:
            bindings = json.load(f)
        for i, m in enumerate(bindings['source_modules']):
            if i % 64 == 0:
                self.runner.check(self.original)
            for artifact in m['compiled']:
                if sha(pathlib.Path(relocate(artifact['path']))) != artifact['sha256']:
                    raise ValueError('retained S1 compiled artifact changed')
        self.proposals = load(self.base / 'proposals.json')['proposals']
        self.adapter = adapter_for(self.original, self.runner, None, self.targets, 'kernel', 'Stage 2 exact source transform')
        self.export_seeds = {m: (self.current_run / 'evidence' / ref['path'], ref['sha256']) for m, ref in self.gate.get('solution_exports', {}).items()}
        original_run = self.adapter.run

        def direct(root, label, *args, output=None):
            if args[0] == 'env':
                if args[1] == 'leanexport' and output is not None and (args[2] in self.export_seeds):
                    seed, expected = self.export_seeds[args[2]]
                    return self.runner.run(label, [sys.executable, '-B', str(R / 'stage1/export_capture.py'), str(seed), str(output), expected, str(self.tool / 'bin/leanexport'), *args[2:]], root)
                return self.runner.run(label, [str(self.tool / 'bin' / args[1]), *args[2:]], root, output=output)
            return original_run(root, label, *args, output=output)
        self.adapter.run = direct
        self.adapter.closure_build = True
        self.adapter.scope_module = 'OAI.NumberTheory.DirichletL.Nonvanishing' if project == 'nonvanishing' else 'Main'
        self.adapter.fresh_kernel_replay = project == 'nonvanishing'
        if project == 'grh':
            self.adapter.config = load(self.original / 'comparator.json') if (self.original / 'comparator.json').exists() else None
        self.versions = dict(self.gate['versions'])
        self.versions['stage2_transform_sha256'] = sha(R / 'stage2/folding.py')
        self.versions['stage2_reader_sha256'] = sha(R / 'stage2/Reader.lean')
        self.versions['stage2_reader_binary_sha256'] = sha(self.reader)
        self.versions['stage2_export_capture_sha256'] = sha(R / 'stage1/export_capture.py')
        if self.versions['native_helper_sha256'] != sha(R / 'stage1/Native.lean'):
            raise ValueError('mandatory gate helper changed')
        frozen = load(self.current_run / 'plan.json')
        if project == 'nonvanishing':
            mapping_path = pathlib.Path(frozen['expected_generated_inventory']['mapping_path'])
        else:
            reference = load(self.current_run / 'reference-input.json')
            ref = load(pathlib.Path(reference['path']) / 'reference-inputs.json') if (pathlib.Path(reference['path']) / 'reference-inputs.json').exists() else None
            mapping_path = pathlib.Path(relocate(str(__import__('pathlib').Path.home()) + '/stage1-runs/sweep-1202/grh-classification/classification.json.gz'))
            if not mapping_path.exists():
                with gzip.open(pathlib.Path(reference['path']) / 'references.json.gz', 'rt') as f:
                    refdata = json.load(f)
                mapping_path = pathlib.Path(refdata['inputs']['original_classification']) / 'classification.json.gz'
        with gzip.open(mapping_path, 'rt') as f:
            self.mapping = json.load(f)
        self.mapping_path = mapping_path
        self.dependency_artifacts = load(pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/generated-g-1204/dependency-anchor-artifacts.json')) if project == 'nonvanishing' else None
        if (self.base / 'baseline-index.json.gz').exists():
            with gzip.open(self.base / 'baseline-index.json.gz', 'rt') as f:
                self.baseline_index = json.load(f)
        else:
            with self.runner.phase('retained compiled inventory; no build', 600):
                self.baseline_index = self.adapter.index(self.original, self.paths)
            with gzip.open(self.base / 'baseline-index.json.gz', 'wt') as f:
                json.dump(self.baseline_index, f)
        self.byname = collections.defaultdict(set)
        for m in self.baseline_index:
            for d in m['declarations']:
                self.byname[d['name']].add(tuple(d['key']))
        self.planner = BatchPlanner(self.index, self.original, self.paths)
        self.all_setup = sum((p.stat().st_size for p in (self.original / '.lake/build/ir').rglob('*.setup.json')))
        self.setup_calibration = None
        self.seed_changes = {}
        self.setup_bound = None
        bound_path = self.base / 'setup-size-bound.json'
        if bound_path.exists():
            bound = load(bound_path)
            if bound['root'] != str(self.original):
                raise ValueError('setup bound uses another input')
            if set(bound['modules']) != {m['module'] for m in self.index}:
                raise ValueError('setup bound omits a root module')
            for module, row in bound['modules'].items():
                p = self.original / '.lake/build/ir' / (module.replace('.', '/') + '.setup.json')
                stat = p.stat()
                if stat.st_size != row['bytes'] or stat.st_mtime_ns != row['mtime_ns'] or sha(p) != row['sha256']:
                    raise ValueError('setup bound input changed')
            self.setup_bound = bound
        self.setup_bytes = {m['module']: (self.original / '.lake/build/ir' / (m['module'].replace('.', '/') + '.setup.json')).stat().st_size for m in self.index}
        atomic(self.base / 'gate-input-binding.json', dict(root=str(self.original), gate_sha256=sha(self.current_run / 'gate.json'), baseline_index_sha256=sha(self.base / 'baseline-index.json.gz'), mapping_path=str(mapping_path), mapping_sha256=sha(mapping_path), all_root_setup_bytes=self.all_setup, targets=self.targets))

    def edits(self, plans):
        return [Edit(p['module'], p['deletion_start'], p['deletion_end'], tuple(sorted(self.byname[p['name']], key=repr)), False) for p in plans]

    def estimate(self, plans, candidate=None):
        changed = resource_changes(plans, self.seed_changes)
        edits = self.edits(changed)
        for p in changed:
            for ref in p.get('references', []):
                if ref['module'] != p['module']:
                    edits.append(Edit(ref['module'], 0, 0, (), False))
        row = self.planner.estimate(edits)
        row['resource_affected_modules'] = sorted(self.affected(edits))
        row['changed_commands_relative_to_seed'] = len(changed)
        extra = (self.all_setup - sum((self.setup_bytes[m] for m in self.affected(edits)))) * 5 // 4
        if self.setup_bound is not None:
            from stage2.setup_budget import bound
            affected = self.affected(edits)
            candidate = candidate or self.original
            extra = sum((bound(row, candidate) for m, row in self.setup_bound['modules'].items() if m not in affected))
            extra += sum((max(0, bound(self.setup_bound['modules'][m], candidate) - self.setup_bytes[m] * 5 // 4) for m in affected))
            row['setup_byte_bound_sha256'] = sha(self.base / 'setup-size-bound.json')
        row['setup_calibration'] = self.setup_calibration
        row['all_root_setup_extra_budget_bytes'] = max(0, extra) if self.setup_calibration is None else 0
        row['prospective_growth_bytes'] += row['all_root_setup_extra_budget_bytes']
        return row

    def calibrate(self, trial):
        """Use a completed same-project warm build to bound setup rewrites by fan-out."""
        state = load(trial / 'status.json')
        audit = load(trial / 'setup-write-audit.json')
        plan = load(trial / 'source-plan.json')
        if not (state.get('published') and state.get('build_passed') and state.get('passed')):
            raise ValueError('setup calibration requires a published complete gate')
        initial_path = trial / 'rounds/0/source-plan.json'
        if (trial / 'disk-plan.json').exists() and 'resource_affected_modules' in load(trial / 'disk-plan.json'):
            initial_affected = set(load(trial / 'disk-plan.json')['resource_affected_modules'])
        elif initial_path.exists():
            initial_affected = self.affected(self.edits(load(initial_path)['changes']))
        else:
            raise ValueError('setup calibration has no frozen initial resource plan')
        outside_initial = [p for p in audit['changed'] if p.removesuffix('.setup.json').replace('/', '.') not in initial_affected]
        if outside_initial:
            raise ValueError('setup calibration wrote outside initial module fan-out: ' + repr(outside_initial))
        calibration = dict(passed=True, audit_sha256=sha(trial / 'setup-write-audit.json'), initial_source_plan_sha256=sha(initial_path) if initial_path.exists() else None, initial_affected_modules=sorted(initial_affected), outside_initial=outside_initial, basis='all modules attempted before any restores, not only the final surviving edits')
        if (trial / 'setup-calibration.json').exists():
            if load(trial / 'setup-calibration.json') != calibration:
                raise ValueError('prior setup calibration changed')
        else:
            atomic(trial / 'setup-calibration.json', calibration)
        if plan['before'] != manifest(self.original):
            raise ValueError('setup calibration uses another retained source input')
        completed_gate = load(trial / 'gate.json')
        self.export_seeds = {m: (trial / 'evidence' / ref['path'], ref['sha256']) for m, ref in completed_gate.get('solution_exports', {}).items()}
        self.seed_root = trial / 'candidate'
        self.seed_changes = {p['lemma']: p for p in plan['changes']}
        self.planner = BatchPlanner(self.index, self.seed_root, {m: self.seed_root / p.relative_to(self.original) for m, p in self.paths.items()})
        self.setup_calibration = dict(trial=str(trial), audit_sha256=sha(trial / 'setup-write-audit.json'), changed_files=len(audit['changed']), changed_bytes=audit['changed_logical_bytes'], outside_affected=0, basis='completed clone build; affected artifacts including setup still budgeted with 25% margin')

    def affected(self, edits):
        found = {e.module for e in edits}
        todo = list(found)
        while todo:
            for m in self.planner.reverse[todo.pop()] - found:
                found.add(m)
                todo.append(m)
        return found

    def context_check(self, candidate, plans, trial):
        callers = collections.defaultdict(set)
        for p in plans:
            if p['kind'] == 'fold':
                callers[p['module']].add(self.ds[p['user']]['name'])
            for ref in p.get('references', []):
                if ref.get('user_name'):
                    callers[ref['module']].add(ref['user_name'])
        batches = []
        out = trial / 'contexts'
        out.mkdir()
        for module, names in callers.items():
            stem = module.replace('.', '/') + '.olean'
            batches.append(dict(module=module, olean=str(candidate / '.lake/build/lib/lean' / stem), other_olean=str(self.original / '.lake/build/lib/lean' / stem), names=sorted(names)))
        seen = set()
        for i, start in enumerate(range(0, len(batches), 8)):
            batch = batches[start:start + 8]
            request = out / (str(i) + '-request.json')
            atomic(request, dict(modules=batch, raw=False, selected_only=True, metadata_only=True, alias_bindings=[p['alias_binding'] for p in plans if p.get('computational')]))
            output = out / (str(i) + '.jsonl')
            self.runner.run('context-exact', [str(self.reader), str(request)], candidate, output=output)
            with output.open() as lines:
                for line in lines:
                    x = json.loads(line)
                    if 'name' not in x:
                        continue
                    seen.add((x['module'], x['name']))
                    if x.get('context_policy') != 'structural-alpha-binder-annotations-v1':
                        raise ValueError('caller checker does not retain binder annotations')
                    if not x.get('context_equal'):
                        raise ValueError('caller universe/instance/type context changed: ' + x['name'])
        if seen != {(m, n) for m, ns in callers.items() for n in ns}:
            raise ValueError('caller context check omitted a declaration')
        from stage1.fastmap import Positions
        edits = collections.defaultdict(list)
        bindings = []
        for p in plans:
            edits[p['path']].append((p['deletion_start'], p['deletion_end'], 0))
            refs = p.get('references')
            if refs is None:
                refs = [dict(path=p['path'], start=p['use_start'], end=p['use_end'], replacement=p['replacement'])]
            for ref in refs:
                edits[ref['path']].append((ref['start'], ref['end'], len(ref['replacement'].encode())))
        loaded = {}
        for p in plans:
            if p['kind'] != 'wrapper':
                continue
            for ref in p['references']:
                module = ref['module']
                if module not in loaded:
                    source = candidate / ref['path']
                    pos = Positions(source.read_bytes())
                    info = load(candidate / '.lake/build/lib/lean' / (module.replace('.', '/') + '.ilean'))
                    resolved = []
                    for encoded, value in info['references'].items():
                        constant = json.loads(encoded).get('c')
                        if constant:
                            for use in value.get('usages', []):
                                resolved.append((constant['n'], pos.byte(*use[:2]), pos.byte(*use[2:4])))
                    loaded[module] = resolved
                start = ref['start'] + sum((size - (b - a) for a, b, size in edits[ref['path']] if b <= ref['start']))
                end = start + len(ref['replacement'].encode())
                callee_start = start + ref.get('callee_start', 0)
                callee_end = start + ref.get('callee_end', len(ref['replacement'].encode()))
                if not any((name == ref['expected_callee'] and callee_start <= a < b <= callee_end for name, a, b in loaded[module])):
                    raise WrapperBindingError('wrapper rewrite resolved to another declaration: ' + str(ref))
                bindings.append(dict(file=ref['path'], start=start, end=end, callee_start=callee_start, callee_end=callee_end, callee=ref['expected_callee'], spelling=ref['replacement']))
        atomic(trial / 'wrapper-bindings.json', dict(passed=True, references=bindings))
        atomic(trial / 'contexts.json', dict(passed=True, commands=len(seen), policy='structural compiled type after binder alpha-renaming, including binder annotations and ordered universe parameters; only native-certified planned computational aliases expanded in non-target caller types'))

    def materialize(self, candidate, plans, trial):
        self.runner.admit('write-source-plan', candidate, 64 * 1024 ** 2, basis='bounded exact source edits and provenance')
        values = render(self.sources, plans)
        changed = []
        for path, value in values.items():
            dest = candidate / path
            if dest.read_bytes() == value:
                continue
            dest.chmod(dest.stat().st_mode | 128)
            dest.write_bytes(value)
            changed.append(path)
        source_before = manifest(self.original)
        source_expected = dict(source_before)
        for path, value in values.items():
            source_expected[path] = hashlib.sha256(value).hexdigest()
        if manifest(candidate) != source_expected:
            raise ValueError('candidate source does not exactly match planned byte edits')
        atomic(trial / 'source-plan.json', dict(schema='stage2-source-exact-v1', before=source_before, after=source_expected, changes=plans, changed_paths=changed))
        return (values, source_expected)

    def attempt(self, plans, label, *, build_seconds=3600, repair_folds=False, protected=(), build_cap_seconds=None):
        trial = self.base / label
        trial.mkdir()
        evidence = trial / 'evidence'
        evidence.mkdir()
        self.runner.evidence = evidence
        self.adapter.evidence = evidence
        if self.last_result and (not load(self.last_result / 'status.json').get('published')):
            candidate = self.last_result / 'candidate'
            if candidate.exists():
                raise ValueError('previous unpublished workspace must be cleaned first')
        candidate = trial / 'candidate'
        setup_before = None
        result = dict(label=label, plans=[p['lemma'] for p in plans], passed=False, started=time.time(), published=False)
        atomic(trial / 'status.json', result)
        expected = inventory_plan(self.baseline_index, self.edits(plans), self.mapping, dependency_artifacts=self.dependency_artifacts)
        atomic(trial / 'inventory-expected.json', expected)
        estimate = self.estimate(plans, candidate)
        atomic(trial / 'disk-plan.json', estimate)
        before_free = shutil.disk_usage(G).free
        finalization = 6500000000 if self.project == 'grh' else 1500000000
        self.runner.space_estimates['build'] = estimate['prospective_growth_bytes'] + finalization
        self.runner.space_estimates['export'] = finalization
        phase = 'admission'
        try:
            timing = pipeline(self.project, self.runner.deadline - time.monotonic(), build_seconds)
            atomic(trial / 'time-plan.json', timing)
            if not timing['admitted']:
                raise BudgetExceeded('whole transaction time admission refused: ' + repr(timing))
            self.runner.admit('pilot-total-growth', G, estimate['prospective_growth_bytes'] + finalization, basis='affected artifacts, setup policy from disk plan, and full kernel/export finalization')
            phase = 'copy'
            with self.runner.phase('clone retained built workspace', 600):
                clone_baseline(self.seed_root, candidate, self.runner, None)
            phase = 'source plan'
            with self.runner.phase('materialize exact source plan', reserves(self.project)['source']):
                values, source_expected = self.materialize(candidate, plans, trial)
            setup_before = {str(p.relative_to(candidate / '.lake/build/ir')): [p.stat().st_ino, p.stat().st_size, p.stat().st_mtime_ns, p.stat().st_ctime_ns] for p in (candidate / '.lake/build/ir').rglob('*.setup.json')}
            environment(candidate, self.version)
            pending = set(estimate['resource_affected_modules'])
            failed_commands = set()
            restored = []
            protected = {p['lemma']: p for p in protected}
            phase = 'build'
            available = self.runner.deadline - time.monotonic()
            cap = build_seconds if build_cap_seconds is None else build_cap_seconds
            if cap < build_seconds:
                raise ValueError('rebuild cap below admitted initial budget')
            effective = build_after_preparation(self.project, available, cap)
            atomic(trial / 'effective-build-time-plan.json', dict(initial_build_seconds=build_seconds, cap_seconds=cap, available_seconds=available, reserved_tail={k: reserves(self.project)[k] for k in ('inventory', 'gate', 'publish')}, effective_build_seconds=effective, rule='recycle only completed copy/source time; full inventory/gate/publication tail reserved'))
            build_seconds = effective
            if build_seconds <= 0:
                raise BudgetExceeded('reserved finalization window reached before rebuild')
            with self.runner.phase('candidate incremental rebuild', build_seconds):
                for rebuild in range(80):
                    round_dir = trial / 'rounds' / str(rebuild)
                    round_dir.mkdir(parents=True)
                    atomic(round_dir / 'source-plan.json', load(trial / 'source-plan.json'))
                    atomic(round_dir / 'inventory-expected.json', expected)
                    result['rebuild_count'] = rebuild + 1
                    if rebuild:
                        from stage2.write_budget import bound
                        remaining_budget = bound(pending, self.planner, candidate)
                        remaining_budget['outside_affected_setup_budget_bytes'] = estimate['all_root_setup_extra_budget_bytes']
                        remaining_budget['finalization_bytes'] = finalization
                        self.runner.space_estimates['build'] = remaining_budget['prospective_growth_bytes'] + estimate['all_root_setup_extra_budget_bytes'] + finalization
                        atomic(round_dir / 'remaining-write-budget.json', remaining_budget)
                    progress = dict(phase='incremental rebuild', rebuild=rebuild + 1, active_commands=len(plans), compiler_rejected=len(failed_commands), restored=len({r['lemma'] for r in restored}), free=shutil.disk_usage(G).free, at=time.time())
                    atomic(trial / 'progress.json', progress)
                    print(json.dumps(dict(trial=str(trial), **progress)), flush=True)
                    try:
                        builds = self.adapter.build(candidate, {m: candidate / p.relative_to(self.original) for m, p in self.paths.items()})
                        break
                    except CommandFailed:
                        if not repair_folds:
                            raise
                        self.quiescent(trial)
                        shutil.copy2(trial / 'quiescent.json', round_dir / 'quiescent.json')
                        from stage2.triage import recovery
                        latest_log = max(evidence.glob('*build-closure.log'), key=lambda p: p.stat().st_mtime_ns)
                        change = recovery(self.project, trial, logs=[latest_log])
                        atomic(round_dir / 'failure-triage.json', change)
                        failed_commands.update(change['suspects'])
                        result['compiler_failed_commands'] = sorted(failed_commands)
                        remaining = {p['lemma']: p for p in change['plans']}
                        if any((remaining.get(i) != p for i, p in protected.items())):
                            result['repair_blocked_by_protected'] = True
                            raise
                        restored.extend(change['restored'])
                        result['restored_commands'] = restored
                        if set(remaining) == set(protected):
                            raise ValueError('all new folds restored; no no-op baseline rebuild')
                        plans[:] = change['plans']
                        result['plans'] = [p['lemma'] for p in plans]
                        expected = inventory_plan(self.baseline_index, self.edits(plans), self.mapping, dependency_artifacts=self.dependency_artifacts)
                        atomic(trial / 'inventory-expected.json', expected)
                        values, source_expected = self.materialize(candidate, plans, trial)
                        changed_paths = set(load(trial / 'source-plan.json')['changed_paths'])
                        changed_modules = {m for m, p in self.paths.items() if str(p.relative_to(self.original)) in changed_paths}
                        from stage2.write_budget import advance
                        pending, write_progress = advance(pending, latest_log.read_text(), changed_modules, self.planner.reverse)
                        if not pending <= set(estimate['resource_affected_modules']):
                            raise BudgetExceeded('repair escapes initial resource fan-out')
                        atomic(round_dir / 'write-progress.json', write_progress)
                else:
                    raise BudgetExceeded('in-workspace rebuild limit')
            result['build_passed'] = True
            phase = 'source inventory and caller contexts'
            atomic(trial / 'progress.json', dict(phase='exact source, inventory and caller-context audit', at=time.time()))
            with self.runner.phase('postbuild exact source and generated inventory', 600):
                if manifest(candidate) != source_expected:
                    raise ValueError('source changed during build')
                actual = self.adapter.index(candidate, self.paths)
                with gzip.open(trial / 'inventory-actual.json.gz', 'wt') as f:
                    json.dump(actual, f)
                check = inventory_check(self.baseline_index, actual, self.edits(plans), expected)
                atomic(trial / 'inventory-check.json', check)
                self.context_check(candidate, plans, trial)
            phase = 'kernel axiom and exact statement gate'
            atomic(trial / 'progress.json', dict(phase='mandatory kernel replay, axiom audit and exact statements', at=time.time()))
            with self.runner.phase('mandatory kernel replay axiom and exact target statement gate', reserves(self.project)['gate']):
                gate = self.adapter.gate(candidate, {m: candidate / p.relative_to(self.original) for m, p in self.paths.items()}, self.owners, self.versions, baseline=self.gate, builds=builds, inventory_audit=check)
                gate = self.adapter.compare(candidate, self.original, self.owners, self.gate, gate)
            atomic(trial / 'gate.json', gate)
            totals = lambda vs: dict(collections.Counter({k: sum((metrics(v)[k] for v in vs.values())) for k in ('files', 'lines', 'leanlean_tokens')}))
            result.update(passed=True, before=totals(self.sources), after=totals(values), source_commands_removed=len(plans), net_compiled_records_removed=sum((len(m['declarations']) for m in self.baseline_index)) - sum((len(m['declarations']) for m in actual)), generated_changes=check['change_counts'])
        except (Exception, KeyboardInterrupt) as e:
            result.update(error=repr(e), failure_type=type(e).__name__, failure_phase=phase)
        finally:
            if setup_before is not None:
                setup_after = {str(p.relative_to(candidate / '.lake/build/ir')): [p.stat().st_ino, p.stat().st_size, p.stat().st_mtime_ns, p.stat().st_ctime_ns] for p in (candidate / '.lake/build/ir').rglob('*.setup.json')}
                changed_setup = sorted((k for k in set(setup_before) | set(setup_after) if setup_before.get(k) != setup_after.get(k)))
                affected = set(estimate['resource_affected_modules'])
                outside = [k for k in changed_setup if k.removesuffix('.setup.json').replace('/', '.') not in affected]
                atomic(trial / 'setup-write-audit.json', dict(before=setup_before, after=setup_after, changed=changed_setup, outside_predicted_affected=outside, changed_logical_bytes=sum((setup_after.get(k, [0, 0])[1] for k in changed_setup)), predicted_affected_modules=len(affected)))
            result.update(finished=time.time(), wall_seconds=time.time() - result['started'], free_before=before_free, free_after=shutil.disk_usage(G).free, peak_rss_bytes=self.runner.peak * 1024, minimum_free_bytes=self.runner.minimum_free_bytes)
            atomic(trial / 'status.json', result)
            self.history.append(result)
            atomic(self.base / 'history.json', self.history)
            self.last_result = trial
            environment(self.original, self.version)
        return (result, trial)

    def quiescent(self, trial):
        candidate = trial / 'candidate'
        import subprocess
        owned = []
        for line in subprocess.check_output(['ps', '-axo', 'pid=,comm='], text=True).splitlines():
            fields = line.strip().split(None, 1)
            if len(fields) != 2 or pathlib.Path(fields[1]).name not in {'lean', 'lake', 'leanchecker', 'leanexport', 'leanc', 'clang', 'clang++', 'cc', 'c++', 'ld', 'ar', 'ranlib'}:
                continue
            pid = int(fields[0])
            probe = subprocess.run(['/usr/sbin/lsof', '-a', '-p', str(pid), '-d', 'cwd', '-Fn'], capture_output=True, text=True)
            cwds = [v[1:] for v in probe.stdout.splitlines() if v.startswith('n/')]
            if any((pathlib.Path(cwd).is_relative_to(candidate) for cwd in cwds)):
                owned.append(pid)
        if owned:
            raise ValueError('cleanup deferred: owned compiler still active ' + repr(owned))
        atomic(trial / 'quiescent.json', dict(at=time.time(), owned_compiler_pids=owned, checked='exact executable names and cwd under private candidate'))

    def clean(self, trial):
        from stage2.workspaces import erase
        from stage2.prepare import snapshot
        if snapshot(self.original) != self.before_snapshot:
            raise ValueError('retained input changed; cleanup reference audit required')
        protected = [self.original, self.seed_root]
        for name in ('grh-closure-retained/work', 'nonvanishing-closure-retained/work', 'grh-m1-recovered', 'nonvanishing-m1'):
            baseline = pathlib.Path(relocate(str(__import__('pathlib').Path.home()) + '/stage1-runs/overnight-1201')) / name
            if baseline.exists():
                protected.append(baseline)
        protected.extend((p.resolve() for p in pathlib.Path(relocate(str(__import__('pathlib').Path.home()) + '/stage1-runs')).glob('*-current')))
        for p in G.glob('*/*/status.json'):
            if load(p).get('published'):
                protected.append(p.parent / 'candidate')
        return erase(trial, protected, self.quiescent)

    def publish(self, trial):
        state = load(trial / 'status.json')
        if not state['passed']:
            raise ValueError('cannot publish failed candidate')
        self.runner.admit('publish-result-receipt', trial, 1024 ** 2, basis='publication hashes and local result link')
        from stage2.prepare import snapshot
        if snapshot(self.original) != self.before_snapshot:
            raise ValueError('retained input changed before publication')
        state['published'] = True
        atomic(trial / 'status.json', state)
        (trial / 'result').symlink_to('candidate', target_is_directory=True)
        atomic(trial / 'publication.json', dict(at=time.time(), gate_sha256=sha(trial / 'gate.json'), source_plan_sha256=sha(trial / 'source-plan.json'), inventory_check_sha256=sha(trial / 'inventory-check.json'), contexts_sha256=sha(trial / 'contexts.json'), wrapper_bindings_sha256=sha(trial / 'wrapper-bindings.json')))
