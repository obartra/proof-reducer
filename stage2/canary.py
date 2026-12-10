# Release export: machine-specific locations replaced with home/environment expressions.
"""Reproduce the two published Nonvanishing aliases from the copied 92-fold seed."""
import fcntl, hashlib, json, pathlib, shutil, time, sys
from stage1.runtime import atomic, sha, manifest
from stage2.paths import volume_policy
from stage2.transaction import Transaction, G, load
project, label = sys.argv[1:3]
if project != 'nonvanishing':
    raise ValueError('migration canary is Nonvanishing only')
policy = volume_policy()
if policy is None:
    raise ValueError('migration canary requires the external policy')
policy.check(G)
lock = (G / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
t = Transaction(project)
seed = G / project / 'pilot-0009'
published = G / project / 'wrappers-0002-001'
for path in (seed, published):
    state = load(path / 'status.json')
    if not (state.get('published') and state.get('passed')):
        raise ValueError('canary source is not published')
t.calibrate(seed)
plans = load(published / 'source-plan.json')['changes']
protected = load(seed / 'source-plan.json')['changes']
if len(plans) - len(protected) != 2:
    raise ValueError('canary must reproduce exactly the two published wrappers')
started = time.time()
row, trial = t.attempt(plans, label, build_seconds=7200, protected=protected)
comparison = dict(passed=False, internal_trial=str(__import__('pathlib').Path.home()) + '/stage2-runs/fold-s2-1205/nonvanishing/wrappers-0002-001', external_trial=str(trial), build_passed=row.get('build_passed'), gate_passed=row['passed'], internal_erases=0)
try:
    if row['passed']:
        internal = pathlib.Path(comparison['internal_trial'])
        old = json.loads((internal / 'gate.json').read_text())
        new = load(trial / 'gate.json')
        checks = {}
        canonical = lambda v: json.dumps(v, sort_keys=True, separators=(',', ':')).encode()
        checks['target_statements_and_axioms'] = canonical(old['statements']) == canonical(new['statements'])
        checks['exact_statement_diff'] = new['exact_statement_diff'] == 'pass'
        checks['all_source_bytes'] = load(trial / 'source-plan.json')['after'] == json.loads((internal / 'source-plan.json').read_text())['after']
        for name in ('contexts.json', 'wrapper-bindings.json'):
            checks[name] = sha(trial / name) == sha(internal / name)
        artifacts = []
        for module in t.paths:
            stem = module.replace('.', '/')
            for suffix in ('.olean', '.olean.private', '.olean.server', '.ilean'):
                a = internal / 'candidate/.lake/build/lib/lean' / (stem + suffix)
                b = trial / 'candidate/.lake/build/lib/lean' / (stem + suffix)
                if not a.exists() and (not b.exists()):
                    continue
                same = a.is_file() and b.is_file() and (sha(a) == sha(b))
                artifacts.append(dict(module=module, suffix=suffix, equal=same))
        checks['compiled_artifacts_byte_exact'] = all((a['equal'] for a in artifacts))
        atomic(trial / 'compiled-byte-comparison.json', dict(checked=len(artifacts), equal=sum((a['equal'] for a in artifacts)), differences=[a for a in artifacts if not a['equal']]))
        internal_status = json.loads((internal / 'status.json').read_text())
        compiler = sum((load(p).get('wall_seconds', 0) for p in (trial / 'evidence').glob('*build-closure.json')))
        oldcompiler = sum((json.loads(p.read_text()).get('wall_seconds', 0) for p in (internal / 'evidence').glob('*build-closure.json')))
        comparison.update(passed=all(checks.values()), checks=checks, artifacts_checked=len(artifacts), artifact_differences=sum((not a['equal'] for a in artifacts)), internal_wall_seconds=internal_status['wall_seconds'], external_wall_seconds=row['wall_seconds'], internal_compiler_seconds=oldcompiler, external_compiler_seconds=compiler, wall_ratio=row['wall_seconds'] / internal_status['wall_seconds'], peak_rss_bytes=row['peak_rss_bytes'], minimum_external_free=row['minimum_free_bytes'], minimum_internal_free=policy.minimum_internal_free, new_accepted_commands=0, new_tokens_saved=0)
    else:
        comparison.update(failure_phase=row.get('failure_phase'), error=row.get('error'))
    atomic(trial / 'canary-comparison.json', comparison)
finally:
    t.clean(trial)
comparison['free_after'] = policy.check(G)
atomic(G / 'migration-canary-result.json', comparison)
print(json.dumps(comparison), flush=True)
raise SystemExit(0 if comparison['passed'] else 1)
