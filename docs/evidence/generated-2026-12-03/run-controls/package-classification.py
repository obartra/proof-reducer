# Release export: machine-specific locations replaced with home/environment expressions.
import gzip, json, hashlib, shutil, subprocess, sys
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated')
F = Path(__file__).parent
sys.path.insert(0, str(R))
from stage1.reference_relax import relax
from stage1.sweep import edits_from
from stage1.runtime import sha, Runner, atomic
name = sys.argv[1]
project = name.split('-')[0]
run = F / name
job = json.loads((F / (name + '-job.json')).read_text())
spec = json.loads((F / (name + '-spec.json')).read_text())
assert job['status'] == 'done' and job['runtime_sources_unchanged'] and (job['exit_code'] == 0)
assert json.loads((run / 'checkpoint.json').read_text()) == dict(complete=True, classification_only=True)
a = spec['argv']
refs = Path(a[a.index('--references') + 1])
prior = Path(a[a.index('--accepted-run') + 1])
ref = json.load(gzip.open(refs / 'references.json.gz', 'rt'))
mapping_path = Path(ref['inputs']['original_classification']) / 'classification.json.gz'
assert sha(mapping_path) == ref['inputs']['original_sha256']
mapping = json.load(gzip.open(mapping_path, 'rt'))
receipt = json.load(gzip.open(run / 'generated-relaxation.json.gz', 'rt'))
selection_path = Path(a[a.index('--proposal-ids') + 1]) if '--proposal-ids' in a else None
selection = json.loads(selection_path.read_text()) if selection_path else None
if selection:
    assert selection['frozen_reference_sha256'] == sha(refs / 'references.json.gz')
_, _, recomputed = relax(ref, mapping, edits_from(json.loads((prior / 'plan.json').read_text())['edits']), retry_retained_a='--retry-retained-a' in a, allowed_ids=selection['command_ids'] if selection else None, retry_lexical='--retry-lexical' in a)
if selection:
    assert receipt['proposal_selection_input'] == dict(path=str(selection_path.resolve()), sha256=sha(selection_path))
for k, v in recomputed.items():
    assert receipt[k] == v, k
assert receipt['frozen_reference_sha256'] == sha(refs / 'references.json.gz') and receipt['accepted_plan_sha256'] == sha(prior / 'plan.json')
for n, h in job['source_hashes'].items():
    assert hashlib.sha256(subprocess.check_output(['git', 'show', job['source_commit'] + ':stage1/' + n], cwd=R)).hexdigest() == h
out = R / 'docs/evidence/generated-2026-12-03' / project / name
assert not out.exists()
out.mkdir(parents=True)
runner = Runner(out, 120, minimum_free=15000000000)
for p in [run / 'generated-relaxation.json.gz', run / 'generated-relaxation-summary.json', run / 'checkpoint.json', *[F / (name + '-' + n + '.json') for n in ('job', 'spec', 'source-reference')]]:
    runner.admit('export-classification-evidence', out, p.stat().st_size + 65536, basis='measured compressed classification/control bytes plus metadata')
    shutil.copy2(p, out / p.name)
atomic(out / 'validation.json', dict(independent_relaxation_recomputed=True, fresh_frozen_graph_check_completed=True, source_commit=job['source_commit'], baseline_builds=0, mapping_sha256=sha(mapping_path), reference_sha256=sha(refs / 'references.json.gz'), accepted_plan_sha256=sha(prior / 'plan.json'), collector_sha256=sha(Path(__file__))))
print(out)
