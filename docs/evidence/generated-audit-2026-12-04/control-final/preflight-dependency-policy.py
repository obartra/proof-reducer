# Release export: machine-specific locations replaced with home/environment expressions.
import json, gzip, sys
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
sys.path.insert(0, str(R))
from stage1.generated_inventory import prepare, check
from stage1.sweep import edits_from
from stage1.runtime import sha, Runner, atomic
G = Path(__file__).parent
run = G / 'nonvanishing-generated-A3'
base = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/overnight-1201/nonvanishing-closure-retained')
index = [r for r in json.loads((base / 'provenance.json').read_text())['modules'] if r.get('compiled_inventory') != 'unavailable']
mapping = json.load(gzip.open(str(__import__('pathlib').Path.home()) + '/stage1-runs/sweep-1202/nonvanishing-classification-v9/classification.json.gz', 'rt'))
trial = json.loads((run / 'evidence/trial-0001.json').read_text())
selected = edits_from(json.loads(Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/relax-e-1203/nonvanishing-refined-recovery/plan.json').read_text())['edits']) + edits_from(trial['edits'])
actual_path = max((f for f in (run / 'evidence').glob('*-index.json') if len(f.name.split('-')[0]) == 6), key=lambda p: p.stat().st_mtime)
actual = json.loads(actual_path.read_text())
artifacts = json.loads((G / 'dependency-anchor-artifacts.json').read_text())
expected = prepare(index, selected, mapping, dependency_artifacts=artifacts)
receipt = check(index, actual, selected, expected)
out = G / 'dependency-policy-preflight'
out.mkdir()
runner = Runner(out, 600, minimum_free=15000000000)
runner.admit('export-offline-policy-check', out, 64 * 1024 ** 2, basis='frozen dependency policy and compiled inventory replay only; no proof certificate')
atomic(out / 'expected.json', expected)
atomic(out / 'check.json', receipt)
atomic(out / 'binding.json', dict(actual_path=str(actual_path), actual_sha256=sha(actual_path), trial_sha256=sha(run / 'evidence/trial-0001.json'), expected_sha256=sha(out / 'expected.json'), check_sha256=sha(out / 'check.json'), no_build=True, no_kernel_gate=True))
print(json.dumps({k: v for k, v in receipt.items() if k != 'generated_changes'}, indent=2))
