# Release export: machine-specific locations replaced with home/environment expressions.
import json, sys, tomllib, hashlib, time, shutil, os
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
sys.path.insert(0, str(R))
from stage1.core import read_sources
from stage1.references import replay_hint_plan
from stage1.sweep import edits_from
from stage1.runtime import Runner, manifest, sha, tree_sha, atomic
from stage1.reference_batches import setup_snapshot, BatchPlanner
G = Path(__file__).parent
old = G / 'nonvanishing-generated-A3'
candidate = old / 'A/candidate'
base = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/overnight-1201/nonvanishing-closure-retained/work')
prior = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/relax-e-1203/nonvanishing-refined-recovery')
assert json.loads((old / 'checkpoint.json').read_text())['complete']
assert not (candidate.parent / 'published-workspace.json').exists()
assert candidate.resolve() == candidate
prior_plan = json.loads((prior / 'plan.json').read_text())
assert not prior_plan.get('hint_edits')
fixed = edits_from(prior_plan['edits'])
first = json.loads((old / 'evidence/trial-0001.json').read_text())
last = json.loads((old / 'evidence/trial-0002.json').read_text())
assert first['build_passed'] and (not first['passed']) and last['reason'].startswith('trial 0002: refused build')
index = [r for r in json.loads((base.parent / 'provenance.json').read_text())['modules'] if r.get('compiled_inventory') != 'unavailable']
config = tomllib.loads(Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/reference-1202/nonvanishing-reference-v9/evidence/000001-lake-config.toml').read_text())
paths = read_sources(base, config)[0]
paths = {r['module']: paths[r['module']] for r in index}
identity = json.loads((old / 'identity.json').read_text())
expected_before = dict(identity['files'])
expected_after = dict(identity['files'])
values = {}
for module, path in paths.items():
    rel = path.relative_to(base).as_posix()
    raw = path.read_bytes()
    expected_before[rel] = hashlib.sha256(replay_hint_plan(raw, module, [*fixed, *edits_from(last['edits'])], [])).hexdigest()
    data = replay_hint_plan(raw, module, [*fixed, *edits_from(first['edits'])], [])
    values[rel] = data
    expected_after[rel] = hashlib.sha256(data).hexdigest()
actual_before = manifest(candidate)
cleanup = old / 'A/evidence/cleanup-candidate.json'
assert actual_before == expected_before or (not actual_before and cleanup.is_file() and (json.loads(cleanup.read_text())['path'] == str(candidate))), 'stopped candidate differs from its trial or certified cleanup'
expected_before = actual_before
setup = setup_snapshot(candidate, paths)
out = G / 'source-reset-private-a3'
out.mkdir()
runner = Runner(out, 600, minimum_free=15000000000)
changed = []
before = shutil.disk_usage(G).free
restored = []
if not actual_before:
    source = (prior / 'result').resolve()
    files = []
    for folder, dirs, names in os.walk(source, followlinks=False):
        dirs[:] = [d for d in dirs if d not in ('.lake', '.git')]
        for name in names:
            origin = Path(folder) / name
            assert not origin.is_symlink()
            files.append(origin)
    need = sum((x.stat().st_size for x in files)) + len(files) * 16384
    assert need < 1000000000
    runner.admit('restore-cleaned-private-source-config', candidate, need, basis='measured 30MB verified-input source/config payload plus metadata; existing setup/cache/git/records untouched')
    for origin in files:
        runner.check(candidate)
        target = candidate / origin.relative_to(source)
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, target)
        restored.append(str(target.relative_to(candidate)))
for rel, data in values.items():
    path = candidate / rel
    if path.read_bytes() != data:
        runner.admit('reset-stopped-private-source', candidate, len(data) + 65536, basis='exact frozen trial source bytes; no imports/config/setup edits')
        tmp = path.with_suffix('.lean.stage1-reset')
        tmp.write_bytes(data)
        tmp.replace(path)
        changed.append(rel)
assert manifest(candidate) == expected_after
assert setup_snapshot(candidate, paths) == setup, 'setup state changed during source-only reset'
cp = {m: candidate / p.relative_to(base) for m, p in paths.items()}
planner = BatchPlanner(index, candidate, cp, seed_root=(prior / 'result').resolve(), reuse_setup=True)
estimate = planner.estimate(edits_from(first['edits']))
receipt = dict(at=time.time(), source_files_reset=changed, source_config_files_restored=restored, cleanup_receipt_sha256=sha(cleanup) if cleanup.exists() else None, before_manifest=tree_sha(expected_before), after_manifest=tree_sha(expected_after), baseline_unchanged=manifest(base) == identity['files'], setup_unchanged=True, setup_state_sha256=tree_sha(setup), first_trial_sha256=sha(old / 'evidence/trial-0001.json'), last_trial_sha256=sha(old / 'evidence/trial-0002.json'), prior_plan_sha256=sha(prior / 'plan.json'), free_before=before, free_after=shutil.disk_usage(G).free, footprint=estimate, proof_trust='none; rebuild/inventory/full kernel gate required')
atomic(out / 'receipt.json', receipt)
atomic(out / 'setup-hashes.json', setup)
print(json.dumps({k: v for k, v in receipt.items() if k != 'source_files_reset'}, indent=2))
print('reset files', len(changed))
