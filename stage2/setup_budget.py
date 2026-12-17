# Release export: machine-specific locations replaced with home/environment expressions.
"""Read-only bound for a possible rewrite of every unchanged Lake setup file.

No compiled artifact margin is reduced. Setup import graphs/configuration are
unchanged by these source transforms; only workspace path prefixes can grow.
"""
import collections, hashlib, json, pathlib, sys, time
from stage1.runtime import atomic
from stage2.transaction import G, M, load

def bound(row, candidate):
    length = len(str(candidate).encode())
    return row['bytes'] + sum((int(count) * max(0, length - int(old)) for old, count in row['workspace_prefix_lengths'].items())) + 32768

def inspect(raw, tool):
    data = json.loads(raw)
    if set(data) != {'plugins', 'package', 'options', 'name', 'isModule', 'importArts', 'dynlibs'}:
        raise ValueError('unsupported Lake setup schema')
    lengths = collections.Counter()
    static = 0

    def visit(value):
        nonlocal static
        if isinstance(value, list):
            for child in value:
                visit(child)
        elif isinstance(value, str):
            if '/.lake/' in value:
                lengths[len(value.split('/.lake/', 1)[0].encode())] += 1
            elif value.startswith(str(tool) + '/'):
                static += 1
            else:
                raise ValueError('unbounded setup artifact path ' + value)
        else:
            raise ValueError('unsupported setup artifact value')
    for arts in data['importArts'].values():
        visit(arts)
    if data['plugins'] or data['dynlibs']:
        raise ValueError('setup has plugins/dynlibs')
    return dict(bytes=len(raw), workspace_prefix_lengths=dict(lengths), static_artifact_paths=static, name=data['name'])
if __name__ == '__main__':
    project = sys.argv[1]
    data = load(M / project / 'input.json')
    root = pathlib.Path(data['root'])
    version = '4.35.0' if project == 'grh' else '4.34.1'
    tool = pathlib.Path(__import__('os').environ.get('PROOF_REDUCER_TOOLCHAINS', str(__import__('pathlib').Path.home()) + '/proof-reducer/work')) / ('lean-' + version + '-darwin_aarch64')
    rows = {}
    started = time.time()
    for i, module in enumerate(data['modules']):
        name = module['module']
        path = root / '.lake/build/ir' / (name.replace('.', '/') + '.setup.json')
        before = path.stat()
        raw = path.read_bytes()
        row = inspect(raw, tool)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or row['name'] != name:
            raise ValueError('setup changed during read')
        row.update(sha256=hashlib.sha256(raw).hexdigest(), mtime_ns=before.st_mtime_ns)
        rows[name] = row
        if i % 256 == 0:
            print(project, 'setup audit', i, flush=True)
    result = dict(schema=1, root=str(root), modules=rows, bytes=sum((r['bytes'] for r in rows.values())), wall_seconds=time.time() - started, policy='input bytes + positive workspace-prefix expansion for every import-artifact path + 32768 bytes per setup; affected compiled artifacts retain 25% margin')
    atomic(G / project / 'setup-size-bound.json', result)
    print(project, 'setup byte bound complete', result['bytes'], flush=True)
