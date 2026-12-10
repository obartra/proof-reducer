"""Checkpointed module reference closure from hash-bound .ilean data; no elaboration."""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import sqlite3
import time

from .archive_cut import load_graph
from .archive_modules import totals
from .runtime import atomic, sha


def reference_edges(data, module):
    """Use the same c.m/c.n identity as Stage 1's declaration reference graph."""
    value = json.loads(data)
    if value.get('module') != module:
        raise ValueError('ilean module identity differs: ' + module)
    result = {}
    for encoded, entry in value.get('references', {}).items():
        ident = json.loads(encoded).get('c')
        if not ident or not entry.get('usages'):
            continue
        owner, name = ident['m'], ident['n']
        if not isinstance(owner, str) or not isinstance(name, str):
            raise ValueError('invalid compiled reference identity')
        if owner != module:
            result.setdefault(owner, dict(name=name, usage=entry['usages'][0]))
    return result


def safe_cut(modules, proposed, edges):
    """Greatest subset with no reference from a survivor, including transitive users."""
    modules, proposed = set(modules), set(proposed)
    if not proposed <= modules:
        raise ValueError('proposed cut contains a non-root module')
    kept = modules - proposed
    todo = deque(sorted(kept))
    reasons = {}
    while todo:
        consumer = todo.popleft()
        for owner in edges.get(consumer, ()):
            if owner in proposed and owner not in kept:
                kept.add(owner)
                reasons[owner] = consumer
                todo.append(owner)
    return proposed - kept, reasons


def index(baseline, out):
    from .volume_guard import active
    guard = active()
    if guard is None:
        raise ValueError('external volume required')
    guard.check(out, need=128 * 1024**2)
    out.mkdir(parents=True, exist_ok=True)
    graph = load_graph(baseline)
    identity = dict(copy_manifest_sha256=sha(baseline/'checkpoints/native-copy/copy-manifest.sha256'),
                    owner_cone_sha256=sha(baseline/'checkpoints/proof-cone/module-cone.json'),
                    policy='ilean-c.m-c.n-transitive-module-retention-v1')
    if (out/'identity.json').exists() and json.loads((out/'identity.json').read_text()) != identity:
        raise ValueError('source reference graph identity differs')
    atomic(out/'identity.json', identity)
    db = sqlite3.connect(out/'references.sqlite3')
    db.executescript('CREATE TABLE IF NOT EXISTS modules(module TEXT PRIMARY KEY,sha TEXT,status TEXT,error TEXT);'
                     'CREATE TABLE IF NOT EXISTS edges(consumer TEXT,owner TEXT,example TEXT,PRIMARY KEY(consumer,owner));')
    ref = sqlite3.connect('file:'+str(baseline/'checkpoints/native-copy/copy.sqlite3')+'?mode=ro',uri=True)
    done = {m for m, in db.execute('SELECT module FROM modules')}
    began = time.monotonic()
    for i, module in enumerate(sorted(graph)):
        if module in done:
            continue
        path = '.lake/build/lib/lean/' + module.replace('.', '/') + '.ilean'
        expected = ref.execute('SELECT sha FROM files WHERE path=?', (path,)).fetchone()
        digest = None
        try:
            data = (baseline/'baseline-cache'/path).read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if not expected or digest != expected[0]:
                raise ValueError('missing or changed compiled references')
            deps = reference_edges(data, module)
            status, error = 'verified', None
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            # Unknown references cannot establish absence. Import closure is a
            # conservative upper bound on names available to this source file.
            deps = {m:dict(unknown_metadata=True) for m in graph[module]}
            status, error = 'conservative-imports', str(exc)
        db.executemany('INSERT INTO edges VALUES(?,?,?)',
                       [(module, m, json.dumps(example)) for m, example in deps.items() if m in graph])
        db.execute('INSERT INTO modules VALUES(?,?,?,?)', (module,digest,status,error))
        done.add(module)
        if len(done) % 256 == 0:
            db.commit()
            guard.check(out, need=128*1024**2)
            atomic(out/'status.json', dict(phase='indexing',done=len(done),total=len(graph),
                                          elapsed_seconds=time.monotonic()-began))
    db.commit()
    rows = defaultdict(set)
    for consumer, owner in db.execute('SELECT consumer,owner FROM edges'):
        rows[consumer].add(owner)
    unknown = [dict(module=m,error=e) for m,e in db.execute("SELECT module,error FROM modules WHERE status!='verified'")]
    db.close();ref.close()
    atomic(out/'status.json', dict(phase='indexed',done=len(done),total=len(graph),
                                  elapsed_seconds=time.monotonic()-began,unknown=unknown,
                                  identity=identity))
    return graph, rows, unknown


def classify(baseline, classification, out, plans):
    graph, refs, unknown = index(baseline, out)
    cone = set(json.loads((baseline/'checkpoints/proof-cone/module-cone.json').read_text())['used_root_modules'])
    db=sqlite3.connect('file:'+str(classification/'classification.sqlite3')+'?mode=ro',uri=True)
    classes=dict(db.execute('SELECT module,class FROM classified'));db.close()
    db=sqlite3.connect('file:'+str(baseline/'checkpoints/measurement/source-metrics.sqlite3')+'?mode=ro',uri=True)
    metrics={m:dict(modules=1,lines=l,tokens=t,bytes=z,physical_lines=p) for m,l,t,z,p in db.execute('SELECT module,lines,tokens,bytes,physical_lines FROM metrics')};db.close()
    cuts={'outside-cone':set(graph)-cone,'class-A':{m for m,c in classes.items() if c=='A'}}
    bindings={}
    for name,path in plans.items():
        cuts[name]=set(json.loads(path.read_text())['removed_modules'])
        bindings[name]=dict(plan=str(path),sha256=sha(path))
    result=dict(identity=json.loads((out/'identity.json').read_text()),unknown_metadata=unknown,
                plans=bindings,whole=totals(set(graph),metrics),cuts={})
    for name,proposed in cuts.items():
        corrected,reasons=safe_cut(graph,proposed,refs)
        row=dict(old=totals(proposed,metrics),corrected_payload=totals(corrected,metrics),
                 retained_by_source_references=totals(set(reasons),metrics),
                 removed_modules=sorted(corrected),retention_referrers=reasons)
        atomic(out/(name+'-source-safe.json'),row)
        result['cuts'][name]={k:v for k,v in row.items() if k not in ('removed_modules','retention_referrers')}
        if name in bindings:
            atomic(out/(name+'-source-reference-gate.json'),dict(passed=not reasons,
                   plan_sha256=bindings[name]['sha256'],reference_identity=result['identity'],
                   unsafe_removed_modules=sorted(reasons),retention_referrers=reasons))
    atomic(out/'classification.json',result)
    atomic(out/'status.json',dict(phase='complete',done=len(graph),total=len(graph),classification=str(out/'classification.json')))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-run',type=Path,required=True)
    p.add_argument('--classification',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--plan',action='append',default=[],help='name=/path/to/plan.json')
    a=p.parse_args()
    plans={k:Path(v) for k,v in (x.split('=',1) for x in a.plan)}
    classify(a.baseline_run,a.classification,a.out,plans)

if __name__=='__main__': main()
