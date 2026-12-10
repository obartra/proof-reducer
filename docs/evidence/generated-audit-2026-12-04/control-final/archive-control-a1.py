# Release export: machine-specific locations replaced with home/environment expressions.
import ast, hashlib, json, shutil, subprocess, time
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
G = Path(__file__).parent
out = R / 'docs/evidence/generated-audit-2026-12-04/control-a1'
out.mkdir(exist_ok=False)
files = ['block-policy.json', 'CURRENT-HANDOFF.json', 'watch-admission.py', 'admission-watch.json', 'admission-watch-launch.json', 'run-reference.py', 'run-fixture.py', 'observe.py', 'collect-result.py', 'new-change-summary.py', 'archive-validation.py', 'forecast.py', 'policy-preflight.py', 'draft-report.py', 'nonvanishing-generated-A1-launch.json', 'nonvanishing-generated-A1-startup-admission.json', 'nonvanishing-generated-A1-new-change-summary.json', 'nonvanishing-generated-A1-source-reference.json', 'nonvanishing-generated-A2-spec.json']
files += [p.name for p in G.glob('admission-forecast-*.json')]
manifest = []
for name in files:
    p = G / name
    if not p.exists():
        continue
    shutil.copy2(p, out / name)
    manifest.append(dict(path=name, sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
base = '2cc2bd2220f3ef75a89f702c3b5fe8d428cc3c58'
gate = {}
for name in ['adapter.py', 'Native.lean', 'runtime.py']:
    before = subprocess.check_output(['git', 'show', base + ':stage1/' + name], cwd=R)
    after = (R / 'stage1' / name).read_bytes()
    assert before == after
    gate[name] = dict(unchanged=True, sha256=hashlib.sha256(after).hexdigest())

def funcs(data):
    return {x.name: ast.dump(x, include_attributes=False) for x in ast.parse(data).body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))}
a = funcs(subprocess.check_output(['git', 'show', base + ':stage1/__main__.py'], cwd=R))
b = funcs((R / 'stage1/__main__.py').read_text())
assert a['check_inventory'] == b['check_inventory']
gate['legacy_source_inventory_function_unchanged'] = True
(out / 'control-manifest.json').write_text(json.dumps(dict(at=time.time(), snapshot='after A1; admission watch still waiting', files=manifest, mandatory_gate_attestation=gate, base_commit=base, head_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip()), indent=2) + '\n')
print('archived', len(manifest), 'controls; mandatory build/kernel/axiom/statement adapter and resource guards byte-identical to PR11')
