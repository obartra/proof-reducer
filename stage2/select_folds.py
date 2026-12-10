# Release export: machine-specific locations replaced with home/environment expressions.
import json, pathlib, collections, sys
from stage2.folding import beta_fold, Skip, render
G = pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage2-runs/fold-s2-1205')
M = pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205')
for project in ('nonvanishing', 'grh'):
    p = G / project
    d = json.loads((M / project / 'intermediate.json').read_text())
    ds = d['commands']
    proposed = json.loads((p / 'proposals.json').read_text())
    metadata = {}
    skips = collections.Counter()
    plans = []
    deleted = set()
    users = set()
    intervals = collections.defaultdict(list)
    for f in [*(p / 'calls').glob('*.jsonl'), *(p / 'calls-expanded').glob('*.jsonl')]:
        for line in f.open():
            x = json.loads(line)
            if 'name' in x:
                metadata[x['name']] = x
    for x in proposed['proposals']:
        a, u = (ds[x['id']], ds[x['user']])
        try:
            if a['name'] not in metadata or u['name'] not in metadata:
                raise Skip('application metadata outside first source cohort')
            if a['id'] in users or u['id'] in deleted:
                raise Skip('fold chain reserved for later fresh inventory')
            if any((v in u['source'].encode()[:x['use']['start'] - u['start']].decode() for v in ('letI', 'haveI', 'local instance'))):
                raise Skip('caller proof has an intervening instance context')
            plan = beta_fold(a, u, x['use'], metadata[a['name']], metadata[u['name']])
            plan.update(fanout=x['fanout'], s1_estimate=x['estimate'])
            additions = [(plan['deletion_start'], plan['deletion_end']), (plan['use_start'], plan['use_end'])]
            if any((start < old_end and old_start < end for start, end in additions for old_start, old_end in intervals[plan['path']])):
                raise Skip('nested/overlapping source use reserved for fresh inventory')
            plans.append(plan)
            intervals[plan['path']].extend(additions)
            deleted.add(a['id'])
            users.add(u['id'])
        except Skip as e:
            skips[str(e)] += 1
    (p / 'fold-plans.json').write_text(json.dumps(dict(plans=plans, skips=skips, metadata_names=len(metadata))) + '\n')
    print(project, len(plans), 'plans; pilot maxfanout', max([x['fanout'] for x in plans[:100]], default=0), 'saving', sum((x['saved_tokens'] for x in plans[:100])), 'skips', dict(skips), flush=True)
