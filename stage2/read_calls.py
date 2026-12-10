# Release export: machine-specific locations replaced with home/environment expressions.
import json, sys, collections
from stage2.run import G, execute, batches, environment
project = sys.argv[1]
all_calls = '--all' in sys.argv[2:]
t, c, e = environment('4.35.0' if project == 'grh' else '4.34.1')
p = G / project
out = p / ('calls-expanded' if all_calls else 'calls')
out.mkdir(exist_ok=True)
proposals = json.loads((p / 'proposals.json').read_text())['proposals']
proposals = proposals[:700] if project == 'nonvanishing' and (not all_calls) else proposals
old = json.loads((p / 'metadata-request.json').read_text())
ids = {x['id'] for x in proposals} | {x['user'] for x in proposals}
ds = json.loads((__import__('pathlib').Path(str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205') / project / 'intermediate.json').read_text())['commands']
names = collections.defaultdict(set)
for i in ids:
    names[ds[i]['module']].add(ds[i]['name'])
modules = [dict(m, names=sorted(names[m['module']])) for m in old if m['module'] in names]
for i, batch in enumerate(batches(modules)):
    request = out / (str(i) + '-request.json')
    request.write_text(json.dumps(dict(modules=batch, raw=False, selected_only=True, metadata_only=True, with_calls=True)) + '\n')
    execute([str(c / 'reader'), str(request)], e, project + '-calls-' + str(i), out / (str(i) + '.jsonl'))
print(project, 'calls complete', flush=True)
