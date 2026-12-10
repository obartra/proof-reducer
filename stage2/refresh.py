"""Revalidate unused fold proposals against a published transformed workspace."""
import collections, json
from stage1.fastmap import Positions
from stage1.runtime import atomic, sha, manifest
from stage2.folding import beta_fold, Skip
from stage2.scheduling import edit_intervals, mapped_span


def source_selection(transaction, plans, accepted, out):
    t = transaction; out.mkdir(exist_ok=True)
    expected = manifest(t.original)
    from stage2.folding import render
    import hashlib
    for path, value in render(t.sources, accepted).items():
        expected[path] = hashlib.sha256(value).hexdigest()
    if manifest(t.seed_root) != expected:
        raise ValueError('published seed differs from cumulative source plan')
    edits = edit_intervals(accepted); survivors = []; skipped = []
    for p in plans:
        try:
            # A moved proof or alias rewrite anywhere in either command requires
            # a genuinely new fold proposal, not reuse of its old context.
            for command in (t.ds[p['lemma']], t.ds[p['user']]):
                a, b = mapped_span(edits, command['path'], command['start'], command['end'])
                if (t.seed_root / command['path']).read_bytes()[a:b] != command['source'].encode():
                    raise ValueError('source command bytes changed')
            survivors.append(p)
        except ValueError as e:
            skipped.append(dict(lemma=p['lemma'], reason=str(e)))
    names = {p['name'] for p in survivors}; refs = collections.defaultdict(set); ileans = []
    for row in t.data['modules']:
        module = row['module']; path = t.seed_root / '.lake/build/lib/lean' / (module.replace('.', '/') + '.ilean')
        info = json.loads(path.read_text()); pos = Positions((t.seed_root / t.paths[module].relative_to(t.original)).read_bytes())
        ileans.append(dict(module=module, sha256=sha(path)))
        for encoded, value in info['references'].items():
            target = json.loads(encoded).get('c', {}).get('n')
            if target not in names: continue
            for use in value.get('usages', []):
                refs[target].add((module, pos.byte(*use[:2]), pos.byte(*use[2:4]), use[4] if len(use)>4 else None))
    eligible = []; requests = collections.defaultdict(set)
    for p in survivors:
        start, end = mapped_span(edits, p['path'], p['use_start'], p['use_end'])
        uses = refs[p['name']]
        if len(uses) != 1 or not any(m == p['module'] and a == start and b <= end and owner == p['into'] for m,a,b,owner in uses):
            skipped.append(dict(lemma=p['lemma'], reason='current .ilean use is no longer the unique proof call')); continue
        eligible.append(p); requests[p['module']].update((p['name'], p['into']))
    atomic(out/'source-selection.json',dict(seed=str(t.seed_root),source_manifest=expected,ileans=ileans,eligible=len(eligible),skipped=skipped,plans=eligible,policy='unchanged full L/U source commands and unique current .ilean proof call'))
    return eligible,requests,skipped


def refresh(transaction, plans, accepted, out):
    t=transaction
    eligible,requests,skipped=source_selection(t,plans,accepted,out)
    metadata = {}; modules = sorted(requests)
    for n, start in enumerate(range(0, len(modules), 8)):
        batch = [dict(module=m, olean=str(t.seed_root/'.lake/build/lib/lean'/(m.replace('.', '/')+'.olean')), names=sorted(requests[m])) for m in modules[start:start+8]]
        request = out / (str(n)+'-request.json'); output = out / (str(n)+'.jsonl')
        atomic(request, dict(modules=batch, raw=False, selected_only=True, metadata_only=True, with_calls=True))
        t.runner.run('refresh-published-fold-calls', [str(t.reader),str(request)], t.seed_root, output=output)
        with output.open() as stream:
            for line in stream:
                value = json.loads(line)
                if 'name' in value: metadata[value['name']] = value
    result = []
    for p in eligible:
        try:
            a, u = t.ds[p['lemma']], t.ds[p['user']]
            proposal = next(x for x in t.proposals if x['id']==p['lemma'])
            q = beta_fold(a,u,proposal['use'],metadata[a['name']],metadata[u['name']],typed=p['form']=='instantiated have')
            q.update(fanout=p['fanout'],s1_estimate=p['s1_estimate'])
            result.append(q)
        except (Skip, KeyError) as e:
            skipped.append(dict(lemma=p['lemma'], reason='fresh compiled call: '+str(e)))
    atomic(out/'refresh.json',dict(seed=str(t.seed_root),source_selection_sha256=sha(out/'source-selection.json'),eligible=len(result),skipped=skipped,plans=result,policy='unchanged full L/U source commands; current unique .ilean proof reference; current compiled application context'))
    return result
