# Release export: machine-specific locations replaced with home/environment expressions.
"""Certify term/universe interfaces before rewriting computational aliases."""
import collections, gzip, json, pathlib, sys
from stage2.run import G, execute, batches, environment
M = pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205')
project = sys.argv[1]
p = G / project
data = json.loads((M / project / 'input.json').read_text())
analysis = json.loads((M / project / 'intermediate.json').read_text())
ds = analysis['commands']
with gzip.open(M / project / 'final/wrappers.json.gz', 'rt') as f:
    wrappers = json.load(f)
names = collections.defaultdict(set)
for wrapper in wrappers:
    if wrapper['statement_equality'] != 'identical':
        continue
    names[wrapper['module']].add(wrapper['name'])
    if wrapper.get('target_module'):
        names[wrapper['target_module']].add(wrapper['target'])
available = {m['module']: m for m in data['modules']}
for kind in ('external', 'aliases', 'additional'):
    request = M / project / (kind + '-request.json')
    if request.exists():
        for module in json.loads(request.read_text()):
            available.setdefault(module['module'], module)
missing = sorted(set(names) - set(available))
out = p / 'wrapper-interfaces'
out.mkdir(exist_ok=True)
modules = [dict(available[m], names=sorted(ns)) for m, ns in names.items() if m in available]
t, c, e = environment('4.35.0' if project == 'grh' else '4.34.1')
result = {}
for i, batch in enumerate(batches(modules)):
    request = out / (str(i) + '-request.json')
    request.write_text(json.dumps(dict(modules=batch, raw=True, selected_only=True, metadata_only=True)) + '\n')
    output = out / (str(i) + '.jsonl')
    execute([str(c / 'reader'), str(request)], e, project + '-wrapper-interfaces-' + str(i), output)
    for line in output.open():
        row = json.loads(line)
        if 'name' in row:
            row['olean'] = available[row['module']]['olean']
            result[row['name']] = row
(p / 'wrapper-interfaces.json').write_text(json.dumps(result) + '\n')
print(project, 'wrapper interfaces', len(result), 'missing modules', missing, flush=True)
