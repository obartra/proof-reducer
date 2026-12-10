# Release export: machine-specific locations replaced with home/environment expressions.
"""Read-only source/compiled-inventory evidence after the candidate heavy job."""
from pathlib import Path
import sys, json, fcntl, sqlite3, hashlib, time
from stage1.archive_cut import configure, require_pin
from stage1.archive_kernel import ArchiveRunner
from stage1.archive_cone import scheduled_source
from stage1.runtime import atomic, sha
from stage1.stream import key
A = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs/rh-archive-1208')
B = A.parent / 'rh-archive-1207'
E = A / 'candidates/A002/records'
project = A / 'candidates/A002/work'
T = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/cold-2026-11-30/lean-4.33.1-darwin_aarch64')
state = json.loads((E / 'job-progress.json').read_text())
if not state['complete'] and (not (E / 'job-error.json').exists()):
    raise SystemExit('Candidate heavy job is active; do not compete with it')
build_state = json.loads((E / 'build-progress.json').read_text())
if not build_state['complete']:
    raise SystemExit('Compiled inputs are not complete')
for module, record in build_state['modules'].items():
    for rel, digest in record['outputs'].items():
        if sha(project / rel) != digest:
            raise ValueError('Checkpointed compiler output changed: ' + rel)
r = ArchiveRunner(E, 1200)
r.rss_limit_kib = 32 * 1024 ** 2
base = ['--baseline-run', str(B), '--source', str(B / 'baseline-cache'), '--project', str(project), '--classification', str(A / 'classification-v2'), '--cohort', str(A / 'classification-v2/a-cohort-low-fanout-2.json'), '--toolchain', str(T), '--out', str(E)]
r.run('source-edit-audit', [sys.executable, '-B', '-m', 'stage1.archive_cut', 'source-check', *base, '--seconds', '600'], A)
lock = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage2-runs/fold-s2-1205/heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
plan = json.loads((E / 'plan.json').read_text())
reader = B / 'checkpoints/proof-cone/reader'
identity = json.loads((reader / 'identity.json').read_text())
binary = reader / 'Native'
if identity['source_sha256'] != hashlib.sha256(scheduled_source().encode()).hexdigest() or identity['binary_sha256'] != sha(binary):
    raise ValueError('Frozen compiled reader identity differs')
modules = plan['rebuild_modules']
old_modules = modules + plan['removed_modules']
sets = {}
headers = {}
receipts = {}
for label, workspace, selected in [('baseline', B / 'baseline-cache', old_modules), ('candidate', project, modules)]:
    configure(workspace, T)
    require_pin(workspace, T, r)
    stamp = str(time.time_ns()) + '-' + label
    request = E / (stamp + '-inventory-request.json')
    output = E / (stamp + '-inventory.jsonl')
    atomic(request, dict(modules=selected, indexed=[]))
    receipts[label] = r.run('read-' + label + '-compiled-inventory', [str(binary), 'stream', str(request), str(output)], workspace)
    current = None
    rows = {}
    complete = []
    hs = {}
    for line in output.read_text().splitlines():
        row = json.loads(line)
        if 'module' in row:
            current = row['module']
            assert current in selected and current not in rows
            rows[current] = []
            hs[current] = row
        elif 'complete' in row:
            assert row['complete'] == current and len(rows[current]) == hs[current]['count']
            complete.append(current)
            current = None
        else:
            assert current is not None
            rows[current].append(row)
    assert current is None and set(complete) == set(selected)
    sets[label] = rows
    headers[label] = hs
changes = {m: dict(before=sets['baseline'][m], after=sets['candidate'][m]) for m in modules if sets['baseline'][m] != sets['candidate'][m]}
if changes:
    raise ValueError('Rebuilt compiled records differ; inspect before making a source-inventory claim')
d = sqlite3.connect('file:' + str(B / 'checkpoints/proof-cone/cone.sqlite3') + '?mode=ro', uri=True)
graph = {m: json.loads(x) for m, x in d.execute('SELECT name,imports FROM modules')}
new_graph = {m: x for m, x in graph.items() if m not in plan['removed_modules']}
for m, row in headers['candidate'].items():
    new_graph[m] = row['imports']

def order(g):
    ordered = {}
    todo = [('Main', False)]
    while todo:
        m, end = todo.pop()
        if m in ordered:
            continue
        if end:
            ordered[m] = len(ordered)
        else:
            todo.append((m, True))
            todo.extend(((x, False) for x in reversed(g[m])))
    return ordered
before, after = (order(graph), order(new_graph))
if [m for m in before if m not in plan['removed_modules']] != list(after):
    raise ValueError('Retained import order changed; global canonical-owner audit required')
removed_rows = []
owner_changes = []
for m in plan['removed_modules']:
    for row in sets['baseline'][m]:
        ident = key(row['key'])
        owners = [v[0] for v in d.execute('SELECT owner FROM declarations WHERE id=?', (ident,)) if v[0] in before]
        old = min(owners, key=before.__getitem__)
        remaining = [x for x in owners if x in after]
        new = min(remaining, key=after.__getitem__) if remaining else None
        used = d.execute('SELECT visited FROM frontier WHERE id=?', (ident,)).fetchone()
        removed_rows.append(dict(module=m, key=row['key'], kind=row['kind'], typeHash=row['typeHash'], canonical_before=old, canonical_after=new, name_in_frozen_cone=bool(used and used[0]), status='planned module removal'))
        if old != new:
            owner_changes.append(dict(key=row['key'], before=old, after=new))
d.close()
unique = {json.dumps(v['key'], sort_keys=True): v for v in owner_changes}
result = dict(complete=True, full_gate_passed=False, no_publication=True, rebuilt_modules=modules, unchanged_rebuilt_record_count=sum((len(v) for v in sets['candidate'].values())), removed_record_occurrences=len(removed_rows), removed_records=removed_rows, removed_occurrences_with_name_in_frozen_cone=sum((v['name_in_frozen_cone'] for v in removed_rows)), canonical_changes=list(unique.values()), canonical_disappearances=sum((v['after'] is None for v in unique.values())), canonical_owner_moves=sum((v['after'] is not None for v in unique.values())), retained_import_order_unchanged=True, reader_identity=identity, receipts=receipts)
atomic(E / 'compiled-inventory-audit.json', result)
print(json.dumps({k: v for k, v in result.items() if k not in ['removed_records', 'canonical_changes', 'receipts']}), flush=True)
