# Release export: machine-specific locations replaced with home/environment expressions.
"""Collect a completed PR G run; never build, prune or erase anything."""
from collections import Counter
from dataclasses import asdict
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
sys.path.insert(0, str(R))
from stage1.core import metrics, read_sources
from stage1.references import replay_hint_plan
from stage1.runtime import Runner, atomic, manifest, sha, tree_sha
from stage1.sweep import edits_from
from stage1.__main__ import check_inventory
F = Path(__file__).parent
project = sys.argv[1]
job_name = sys.argv[2] if len(sys.argv) > 2 else project
job = json.loads((F / (job_name + '-job.json')).read_text())
spec = json.loads((F / (job_name + '-spec.json')).read_text())
run = Path(spec['argv'][spec['argv'].index('--out') + 1])
binding_path = F / 'runtime-git-bindings.json'
bindings = json.loads(binding_path.read_text()) if binding_path.exists() else {}
source_commit = bindings.get(job_name, {}).get('runtime_commit', job['source_commit'])
assert job['status'] in {'done', 'failed'} and job['runtime_sources_unchanged']
assert json.loads((run / 'checkpoint.json').read_text())['complete']
baseline_run = Path(spec['argv'][spec['argv'].index('--resume-verified') + 1])
prior = Path(spec['argv'][spec['argv'].index('--accepted-run') + 1])
baseline = (baseline_run / 'work').resolve()
result = (run / 'result').resolve()
identity = json.loads((run / 'identity.json').read_text())
assert manifest(baseline) == identity['files'], 'baseline changed'
plan = json.loads((run / 'plan.json').read_text())
prior_plan = json.loads((prior / 'plan.json').read_text())
reference_dir = Path(spec['argv'][spec['argv'].index('--references') + 1])
graph = json.load(gzip.open(reference_dir / 'references.json.gz', 'rt'))
mapping_path = Path(graph['inputs']['original_classification']) / 'classification.json.gz'
assert sha(mapping_path) == graph['inputs']['original_sha256']
mapping = json.load(gzip.open(mapping_path, 'rt'))
from stage1.reference_relax import relax
original_graph = graph
selection_path = Path(spec['argv'][spec['argv'].index('--proposal-ids') + 1]) if '--proposal-ids' in spec['argv'] else None
selection = json.loads(selection_path.read_text()) if selection_path else None
if selection:
    assert selection['frozen_reference_sha256'] == sha(reference_dir / 'references.json.gz')
graph, relaxed_ids, relax_receipt = relax(graph, mapping, edits_from(prior_plan['edits']), retry_retained_a='--retry-retained-a' in spec['argv'], allowed_ids=selection['command_ids'] if selection else None, retry_lexical='--retry-lexical' in spec['argv'], all_relaxed_a='--all-relaxed-a' in spec['argv'])
recorded = json.loads((run / 'generated-relaxation-summary.json').read_text())
for key, value in relax_receipt.items():
    if key != 'dropped_edges':
        assert recorded[key] == value, ('relaxed classification changed', key)
assert recorded['frozen_reference_sha256'] == sha(reference_dir / 'references.json.gz')
if selection_path:
    assert recorded['proposal_selection_input'] == dict(path=str(selection_path.resolve()), sha256=sha(selection_path))
paths = read_sources(baseline, tomllib.loads((reference_dir / 'evidence/000001-lake-config.toml').read_text()))[0]
index = json.loads((baseline_run / 'provenance.json').read_text())['modules']
index = [r for r in index if r.get('compiled_inventory') != 'unavailable']
paths = {m: paths[m] for m in {r['module'] for r in index}}
assert set(paths) == {r['module'] for r in index}
edits = edits_from(plan['edits'])
before_edits = edits_from(prior_plan['edits'])
from stage1.expected_inventory import load_publication
assert plan['compiled_family_coverage'] == 'source-exact-generated-audit-v1'
after_index = load_publication(run, index, edits, plan)
if prior_plan.get('compiled_family_coverage') in {'expected-generated-v1', 'source-exact-generated-audit-v1'}:
    before_index = load_publication(prior, index, before_edits, prior_plan)
else:
    before_gone = {k for e in before_edits for k in e.keys}
    before_index = [{**row, 'declarations': [d for d in row['declarations'] if tuple(d['key']) not in before_gone]} for row in index if row['module'] not in {e.module for e in before_edits if e.whole}]
expected = dict(identity['files'])

def measured(cuts, hints):
    total = Counter()
    seen = set()
    values = {}
    for module, path in paths.items():
        relative = path.relative_to(baseline).as_posix()
        data = replay_hint_plan(path.read_bytes(), module, cuts, hints)
        values[relative] = data
        if relative not in seen:
            total.update(metrics(data))
            seen.add(relative)
    gone = {k for e in cuts for k in e.keys}
    total['declarations'] = sum((tuple(d['key']) not in gone for row in index for d in row['declarations']))
    return (dict(total), values)
before, _ = measured(before_edits, prior_plan.get('hint_edits', []))
after, values = measured(edits, plan.get('hint_edits', []))
before['declarations'] = sum((len(row['declarations']) for row in before_index))
after['declarations'] = sum((len(row['declarations']) for row in after_index))
for relative, data in values.items():
    expected[relative] = hashlib.sha256(data).hexdigest()
assert manifest(result) == expected, 'result source not reconstructed by exact plan'
observed = Counter()
for relative in values:
    observed.update(metrics((result / relative).read_bytes()))
assert all((observed[k] == after[k] for k in ('files', 'lines', 'leanlean_tokens')))
results = json.loads((run / 'reference-results.json').read_text())
assert before == results['before'] and after == results['after'], (before, after, results['before'], results['after'])
rows = {(r['module'], r['start'], r['end']): r for r in graph['commands']}
old = {(e.module, e.start, e.end) for e in before_edits}
new = [e for e in edits if (e.module, e.start, e.end) not in old]
classes = Counter((rows[e.module, e.start, e.end]['classification'] for e in new))
assert all((rows[e.module, e.start, e.end]['command_id'] in relaxed_ids for e in new)), 'new cuts outside independent source-closed relaxed cohort'
assert not classes['C']
class_a = [e for e in new if rows[e.module, e.start, e.end]['classification'] == 'A']
after_a, _ = measured([*before_edits, *class_a], prior_plan.get('hint_edits', []))
after_a['declarations'] = after['declarations']
assert after_a == results['phases']['A']['after']
gate = json.loads((run / 'gate.json').read_text())
trusted = json.loads((baseline_run / 'evidence/baseline.json').read_text())
assert gate['passed'] and gate['tier'] == 'kernel'
assert {n: (v['type'], v['module']) for n, v in gate['statements'].items()} == {n: (v['type'], v['module']) for n, v in trusted['statements'].items()}
exports = {}
for mod, ref in gate.get('solution_exports', {}).items():
    path = Path(ref['path'])
    if not path.is_absolute():
        path = run / 'evidence' / path
    actual = sha(path)
    assert actual == ref['sha256']
    exports[mod] = dict(path=str(path), bytes=path.stat().st_size, sha256=actual, equals_baseline=actual == trusted['solution_exports'][mod]['sha256'])
winning_trial = None
if new:
    trials = [json.loads(p.read_text()) for p in sorted((run / 'evidence').glob('trial-*.json'))]
    final_active = {(e.module, e.start, e.end) for e in new}
    phase = 'B' if classes['B'] else 'A'
    trial_active = {(e.module, e.start, e.end) for e in new if rows[e.module, e.start, e.end]['classification'] == phase}
    matches = [t for t in trials if t['phase'] == phase and t.get('passed') and t.get('full_gate') and ({(e['module'], e['start'], e['end']) for e in t['edits']} == trial_active)]
    assert matches, 'no full-gate trial matches final source'
    winning_trial = matches[-1]
    audit = gate['axiom_audit']['evidence']
    audit_number = int(Path(audit).name.split('-')[0])
    candidates = [p for p in (run / 'evidence').glob('*-index.json') if int(p.name.split('-')[0]) < audit_number]
    actual_index = json.loads(max(candidates, key=lambda p: int(p.name.split('-')[0])).read_text())
    assert actual_index == after_index, 'gate inventory differs from bound actual inventory'
    binding = winning_trial['expected_generated_inventory']
    assert binding == plan['expected_generated_inventory']
    pre = winning_trial['pre_build_expected_inventory']
    assert sha(Path(pre['path'])) == pre['sha256'] == binding['expected']['sha256']
    build_times = [row['started_at'] for row in gate['build'] if 'started_at' in row]
    if build_times:
        assert Path(pre['path']).stat().st_mtime <= min(build_times)
    assert sum((len(row['declarations']) for row in actual_index)) == after['declarations']
    receipt_rows = [*gate['build'], gate['axiom_audit']]
    for replay in gate['kernel_replay']:
        receipt_rows.append(replay['replay'])
        if replay.get('export_receipt'):
            receipt_rows.append(replay['export_receipt'])
    assert gate['kernel_replay'], 'no fresh stock kernel replay'
    for receipt in receipt_rows:
        assert receipt['exit_code'] == 0 and (not receipt.get('stopped'))
        log = Path(receipt['log'])
        if not log.is_absolute():
            log = run / 'evidence' / log
        assert sha(log) == receipt['log_sha256']
    snapshot = result.parent / 'verified-copy.json'
    if snapshot.exists():
        copy = json.loads(snapshot.read_text())
        assert copy['manifest_sha256'] == tree_sha(expected)
        assert sha(Path(copy['gate'])) == copy['gate_sha256']
for name, digest in job['source_hashes'].items():
    assert sha(F / (job_name + '-source-snapshot') / name) == digest
    assert hashlib.sha256(subprocess.check_output(['git', 'show', source_commit + ':stage1/' + name])).hexdigest() == digest
out = R / 'docs/evidence/generated-audit-2026-12-04' / project / job_name
if len(sys.argv) > 3:
    out = out / sys.argv[3]
if out.exists() and any(out.iterdir()):
    raise ValueError('collection output already contains evidence; choose a new output')
out.mkdir(parents=True, exist_ok=True)
runner = Runner(out, 1800, minimum_free=15000000000)
copy_files = ['generated-relaxation.json.gz', 'generated-relaxation-summary.json', 'class-a-batches.json', 'identity.json', 'gate.json', 'size.json', 'plan.json', 'provenance.json', 'reference-results.json', 'hint-provenance.json', 'trial-summary.json', 'reference-input.json', 'checkpoint.json']
for kind in ('expected', 'actual', 'check'):
    copy_files.append('evidence/' + plan['expected_generated_inventory'][kind]['path'])
for filename in copy_files:
    path = run / filename
    filename = Path(filename).name
    if not path.exists():
        continue
    runner.admit('copy-result-evidence', out, path.stat().st_size + 65536, basis='evidence logical bytes plus metadata')
    if path.stat().st_size > 2000000 or filename == 'reference-results.json':
        with path.open('rb') as source, gzip.open(out / (filename + '.gz'), 'wb') as dest:
            shutil.copyfileobj(source, dest)
    else:
        shutil.copy2(path, out / filename)
for name in ('job', 'spec', 'source-reference'):
    source = F / (job_name + '-' + name + '.json')
    runner.admit('copy-control-evidence', out, source.stat().st_size + 65536, basis='control receipt logical bytes')
    shutil.copy2(source, out / (name + '.json'))
if selection_path:
    runner.admit('copy-proposal-selection', out, selection_path.stat().st_size + 65536, basis='hash-bound selection input')
    shutil.copy2(selection_path, out / 'proposal-ids.json')
captures = []
for path in (run / 'evidence').glob('*.capture.json'):
    row = json.loads(path.read_text())
    captures.append(dict(path=str(path), sha256=sha(path), capture=row))
    if row['complete']:
        assert sha(Path(row['output'])) == row['fresh_stdout_sha256']
with gzip.open(out / 'fresh-export-captures.json.gz', 'wt') as stream:
    json.dump(captures, stream, sort_keys=True)
history = [json.loads(p.read_text()) for p in sorted((run / 'evidence').glob('trial-*.json'))]
with gzip.open(out / 'trials.json.gz', 'wt') as stream:
    json.dump(history, stream, sort_keys=True)
receipts = []
for path in sorted((run / 'evidence').glob('*.json')):
    if path.name[0].isdigit() and len(path.name.split('-')[0]) > 8:
        row = json.loads(path.read_text())
        if 'log' in row:
            log = run / 'evidence' / row['log']
            assert sha(log) == row['log_sha256']
        receipts.append(dict(path=str(path), sha256=sha(path), receipt=row))
with gzip.open(out / 'receipts.json.gz', 'wt') as stream:
    json.dump(receipts, stream, sort_keys=True)
try:
    check_inventory(index, after_index, edits)
    legacy_inventory = dict(passed=True)
except ValueError as exc:
    legacy_inventory = dict(passed=False, reason=str(exc))
report = dict(legacy_inventory=legacy_inventory, project=project, baseline=str(baseline), prior_result=str((prior / 'result').resolve()), result=str(result), source_commit=source_commit, source_tree_sha256=tree_sha(expected), source_plan_reconstruction=True, baseline_manifest_unchanged=True, gate_passed=True, fresh_winning_trial=winning_trial['number'] if winning_trial else None, exact_inventory_rechecked=winning_trial is not None, fresh_replay_receipts_verified=winning_trial is not None, before=before, after_A=after_a, after_B=after, accepted_commands=dict(classes), exports=exports, gate_sha256=sha(run / 'gate.json'), job=job, results={k: v for k, v in results.items() if k != 'classes'}, collector_sha256=sha(Path(__file__)), note='Compiled declaration counts include root-package repeated generated records. Bound withdrawals are not necessity proofs.')
atomic(out / 'independent-result-validation.json', report)
print(json.dumps({k: report[k] for k in ['project', 'result', 'before', 'after_A', 'after_B', 'accepted_commands', 'fresh_winning_trial']}))
