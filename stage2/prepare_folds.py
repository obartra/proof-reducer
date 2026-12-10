# Release export: machine-specific locations replaced with home/environment expressions.
"""Select an independent same-context pilot, with frozen reference/metadata requests."""
import collections, json, os, pathlib, re, sys
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
from stage2.folding import signature, Skip
from stage2.wrappers import logical
from stage1.leanlean_tokens import remove_lean_comments
G = pathlib.Path(os.environ.get('STAGE2_RUN_ROOT', str(__import__('pathlib').Path.home()) + '/stage2-runs/fold-s2-1205'))
M = pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205')
for project in sys.argv[1:] or ('nonvanishing', 'grh'):
    d = json.loads((M / project / 'input.json').read_text())
    analysis = json.loads((M / project / 'intermediate.json').read_text())
    ds = analysis['commands']
    ss = analysis['singles']
    root = pathlib.Path(d['root'])
    p = G / project
    p.mkdir(exist_ok=True)
    targets = set(json.loads((pathlib.Path(d['run']) / 'identity.json').read_text())['targets'])
    sources = {m['module']: pathlib.Path(m['source']).read_bytes() for m in d['modules']}
    skips = collections.Counter()
    proposals = []
    used = set()
    removed = set()
    refindex = collections.defaultdict(list)
    for ref in d['references']:
        refindex[ref['target']].append(ref)
    for x in sorted(ss, key=lambda x: (x['rebuild_fanout'], -x['fold_header_token_upper_bound'], x['name'])):
        a, u = (ds[x['id']], ds[x['user_id']])
        try:
            if a['name'] in targets:
                raise Skip('target theorem')
            if x['decorated'] or a['compound']:
                raise Skip('retained attribute/compound class')
            if x['position'] != 'body':
                raise Skip('statement-position use')
            if x['module'] != x['use_module']:
                raise Skip('cross-module proof closure/context not yet certified')
            if logical(a['name']).rsplit('.', 1)[0] != logical(u['name']).rsplit('.', 1)[0]:
                raise Skip('namespace context differs')
            raw = sources[a['module']]
            before = remove_lean_comments(raw[:a['start']].decode(), mask_strings=True)
            between = remove_lean_comments(raw[a['end']:u['start']].decode(), mask_strings=True)
            if a['end'] > u['start']:
                raise Skip('use precedes source command')
            if re.search('^\\s*(?:namespace|section|end|variable|include|omit|universe|open|attribute|instance|local|scoped|set_option)\\b', between, re.M):
                raise Skip('intervening lexical/instance context change')
            signature(a['source'])
            refs = [r for r in refindex[a['name']] if r['module'] == u['module'] and u['start'] <= r['start'] < u['end']]
            refs = list({(r['start'], r['end']): r for r in refs}.values())
            if len(refs) != 1:
                raise Skip('unique source occurrence could not be rebound')
            proposals.append(dict(id=a['id'], user=u['id'], fanout=x['rebuild_fanout'], estimate=x['fold_header_token_upper_bound'], use=refs[0]))
        except Skip as e:
            skips[str(e)] += 1
    names = collections.defaultdict(set)
    for x in proposals:
        names[ds[x['id']]['module']].update((ds[x['id']]['name'], ds[x['user']]['name']))
    modules = {m['module']: m for m in d['modules']}
    request = [dict(modules[m], names=sorted(ns)) for m, ns in names.items()]
    (p / 'metadata-request.json').write_text(json.dumps(request) + '\n')
    (p / 'proposals.json').write_text(json.dumps(dict(proposals=proposals, skips=skips, root=str(root), run=d['run'])) + '\n')
    print(project, len(proposals), 'same-context proposals;', dict(skips), flush=True)
