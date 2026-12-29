"""Experimental root-only compiled planning, never kernel evidence.

Compiled module data certifies canonical ownership and exact target reachability,
including shared foreign proof realizations. Dependency bodies are traversed
transiently for that certificate, but are not indexed or serialized. No dependency
environment is imported by the collector. Default analysis and proof gates remain
unchanged; the authentic source parser still imports syntax dependencies.
"""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import sqlite3
import sys
import zlib

from .native_helpers import run
from .runtime import atomic, sha, CommandFailed
from .stream import choose_owner, key

HELPER = Path(__file__).with_name('RootAnalysis.lean')
POLICY = 'compiled-root-analysis-certified-shared-proofs-interpreted-parser-v3'


def import_order(graph, roots):
    states, order = {}, {}
    stack = [(name, False) for name in reversed(sorted(roots))]
    while stack:
        name, finished = stack.pop()
        if states.get(name) == 2:
            continue
        if finished:
            states[name] = 2
            order[name] = len(order)
            continue
        if states.get(name) == 1:
            raise ValueError('compiled module import cycle')
        if name not in graph:
            raise ValueError('missing compiled module imports: ' + name)
        states[name] = 1
        stack.append((name, True))
        stack.extend((child, False) for child in reversed(graph[name]))
    return order


class CompiledRootData:
    def __init__(self, rows, roots, certificate=None):
        self.roots = set(roots)
        self.rows = {}
        for row in rows:
            name = row['module']
            if name in self.rows or bool(row['root']) != (name in self.roots):
                raise ValueError('compiled root boundary or duplicate module')
            records = row['records']
            if len({key(r['key']) for r in records}) != len(records):
                raise ValueError('duplicate declaration within compiled module')
            if row['total'] < len(records) or (row['root'] and row['total'] != len(records)):
                raise ValueError('incomplete root declaration inventory')
            self.rows[name] = row
        if not self.roots <= self.rows.keys():
            raise ValueError('missing root module')
        self.graph = {m: r['imports'] for m, r in self.rows.items()}
        self.order = import_order(self.graph, self.roots)
        if set(self.order) != self.rows.keys():
            raise ValueError('compiled metadata crossed the root import closure')
        self.root_keys = {key(r['key']) for m in self.roots for r in self.rows[m]['records']}
        self.entries = defaultdict(list)
        self.foreign_root_keys = set()
        self.certificate = certificate
        for module, row in self.rows.items():
            if not row['root'] and self.roots.intersection(row['imports']):
                raise ValueError('dependency module imports root package; minimal boundary unsupported')
            for r in row['records']:
                ident = key(r['key'])
                if not row['root'] and ident in self.root_keys:
                    self.foreign_root_keys.add(ident)
                self.entries[ident].append((module, r['edges'], r['kind'], str(r['typeHash'])))
        for ident, entries in self.entries.items():
            choose_owner(entries, ident, self.order)
        for module in self.roots:
            for r in self.rows[module]['records']:
                for edge in r['edges']:
                    if key(edge) not in self.entries:
                        raise ValueError('compiled root reference has no authenticated owner')

    def index(self):
        return [dict(module=m, imports=self.rows[m]['imports'], declarations=[
            dict(key=r['key'], name=r['name'], theorem=r['theorem'],
                 canonical_module=choose_owner(self.entries[key(r['key'])], key(r['key']), self.order)[0])
            for r in self.rows[m]['records']]) for m in sorted(self.roots)]

    def cone(self, modules, targets):
        if self.certificate is not None:
            c = self.certificate
            if set(c['roots']) != set(modules) or c['targets'] != list(targets):
                raise ValueError('compiled cone certificate context differs')
            if any(key(k) not in self.root_keys for k in c['root_cone']):
                raise ValueError('compiled root cone escaped its authenticated scope')
            cone_keys = [key(k) for k in c['root_cone']]
            owners = {key(r['key']): r['module'] for r in c['owners']}
            if len(set(cone_keys)) != len(cone_keys) or len(owners) != len(c['owners']) or set(owners) != set(cone_keys):
                raise ValueError('compiled cone owner certificate is incomplete or duplicated')
            for ident, owner in owners.items():
                if choose_owner(self.entries[ident], ident, self.order)[0] != owner:
                    raise ValueError('compiled cone canonical owner differs')
            return dict(cone=c['root_cone'], owners=c['owners'],
                        scope='exact compiled cone restricted to root-stored keys, including foreign theorem realizations')
        if self.foreign_root_keys:
            raise ValueError('foreign root realization requires a compiled cone certificate')
        order = import_order(self.graph, modules)
        visited, pending, owners = set(), [key(t.split('.')) for t in targets], []
        while pending:
            ident = pending.pop()
            if ident in visited:
                continue
            entries = [e for e in self.entries.get(ident, []) if e[0] in order]
            owner, edges = choose_owner(entries, ident, order)
            visited.add(ident)
            owners.append(dict(key=json.loads(ident), module=owner))
            if owner in self.roots:
                pending.extend(key(edge) for edge in edges)
        owners.sort(key=lambda r: key(r['key']))
        return dict(cone=[r['key'] for r in owners], owners=owners,
                    scope='root cone and direct external frontier; dependency bodies excluded')

    def root_database(self, path):
        """Same root declaration rows consumed by the ordinary reference graph."""
        if path.exists():
            raise ValueError('refusing to overwrite root metadata database')
        with sqlite3.connect(path) as db:
            db.executescript('CREATE TABLE modules(name TEXT PRIMARY KEY,indexed INTEGER,imports TEXT);'
                'CREATE TABLE declarations(id TEXT,owner TEXT,edges TEXT,kind TEXT,type_hash TEXT,PRIMARY KEY(id,owner));')
            for m in sorted(self.roots):
                db.execute('INSERT INTO modules VALUES (?,1,?)', (m, key(self.graph[m])))
                db.executemany('INSERT INTO declarations VALUES (?,?,?,?,?)', [
                    (key(r['key']), m, zlib.compress(key(r['edges']).encode(), level=1),
                     r['kind'], str(r['typeHash'])) for r in self.rows[m]['records']])
                db.commit()
        return path


def collect(adapter, root, modules, out, *, targets=None, separate=()):
    """Read roots fully and only required dependency name/owner metadata.

    Each separate module gets its own inventory, because it can repeat names of
    the roots. It shares the dependency files that are read for them.
    """
    roots = set(modules)
    request = adapter.new_path('root-analysis-request')
    targets = list(adapter.targets if targets is None else targets)
    atomic(request, dict(modules=sorted(roots), targets=targets, closure=True, separate=sorted(separate)))
    capture = Path(__file__).with_name('stream_capture.py')
    def start(program):
        output = adapter.new_path('root-analysis-data', '.jsonl.gz')
        return adapter.runner.run('root-compiled-closure',
            [sys.executable, str(capture), str(output), 'lake', 'env', *program, str(request), '-'], root), output
    receipt, output = run(adapter, root, HELPER, start)
    with gzip.open(output, 'rt') as handle:
        records = [json.loads(line) for line in handle]
    if len(records) < 3 or records[-1].get('complete') is not True or 'root_cone' not in records[-2]:
        raise ValueError('incomplete compiled root closure')
    footer, certificate, rows = records[-1], records[-2], records[:-2]
    if footer['modules'] != len(rows) or certificate['roots'] != sorted(roots) or certificate['targets'] != targets:
        raise ValueError('compiled closure coverage/context differs')
    everything = {r['module']: r for r in rows}
    rows = [r for r in rows if not r.pop('separate')]
    data = CompiledRootData(rows, roots, certificate)
    data.separate = {}
    for module in sorted(separate):
        closure = import_order({m: r['imports'] for m, r in everything.items()}, [module])
        data.separate[module] = CompiledRootData([dict(everything[m], root=m == module) for m in closure], [module])
    path = out/'root-analysis-data.json.gz'
    with gzip.open(path, 'wt') as handle:
        json.dump(rows, handle, sort_keys=True)
    atomic(out/'root-analysis-receipt.json', dict(policy=POLICY, helper_sha256=sha(HELPER),
        data_sha256=sha(path), roots=len(roots), dependency_modules=len(rows)-len(roots),
        dependency_records=sum(len(r['records']) for r in rows if not r['root']),
        dependency_bodies_indexed=False, dependency_bodies_walked_for_exact_cone=True,
        environment_imported=False, receipts=[dict(receipt=receipt, request_sha256=sha(request),
            output_sha256=sha(output), input_bytes=footer['input_bytes'])],
        shared_foreign_realizations=len(data.foreign_root_keys),
        caveat='Compiled parts and transient constant pointers supply exact shared-proof reachability. Dependency bodies are not indexed or serialized; this is not proof evidence.'))
    return data


def inventory(adapter, root, modules, out, separate=()):
    """List compiled declarations, like `adapter.index`, without importing Mathlib."""
    out.mkdir(exist_ok=True)
    try:
        data = collect(adapter, root, set(modules) - set(separate), out, targets=[], separate=separate)
        return [*data.index(), *(r for m in sorted(separate) for r in data.separate[m].index())]
    except (ValueError, CommandFailed) as exc:
        if isinstance(exc, CommandFailed) and exc.receipt['exit_code'] < 0:
            raise
        atomic(out/'root-analysis-skipped.json', dict(reason=str(exc)))
        return adapter.index(root, modules)
