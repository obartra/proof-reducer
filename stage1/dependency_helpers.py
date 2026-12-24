"""Freeze exact, dependency-owned theorem occurrences before merged builds."""
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess

from .generated_inventory import dependency_sources, prepare
from .ilean import read as read_ilean
from .runtime import sha


def candidates(mapping):
    """Only unmapped baseline congruence lemmas without an authored range."""
    result = defaultdict(set)
    authored = {a for c in mapping['commands'] for a in c['anchors']}
    for row in mapping['records']:
        key = tuple(row['key'])
        if (len(key) < 2 or key[-1] != 'congr_simp' or
                not all(isinstance(k, str) and k and '.' not in k for k in key)):
            continue
        name = '.'.join(key)
        if row.get('command_id') is not None or name in authored:
            continue
        evidence = mapping['ilean_evidence'].get(row['module'])
        if not evidence:
            continue
        path = Path(evidence['path'])
        if sha(path) != evidence['sha256']:
            raise ValueError('root declaration evidence changed')
        if name not in read_ilean(path, row['module'])['decls']:
            result['.'.join(key[:-1])].add(row['module'])
    return result


def discover(root, packages, mapping, runner):
    wanted = candidates(mapping)
    manifest = root/'lake-manifest.json'
    if not wanted or not manifest.is_file():
        return [], {}
    pins = json.loads(manifest.read_bytes())
    if not packages.resolve().is_relative_to(root.resolve()):
        raise ValueError('dependency package directory escapes project')
    if (root/pins.get('packagesDir', '.lake/packages')).resolve() != packages.resolve():
        raise ValueError('dependency package directory differs')
    owners = defaultdict(list)
    # Filter on the serialized names first. Only parsed declaration selections
    # with independently verified spelling can grant authority.
    pattern = re.compile(b'|'.join(re.escape(json.dumps(n, ensure_ascii=False).encode())
                                   for n in sorted(wanted)))
    for pin in pins['packages']:
        rev = pin.get('rev', '')
        if (pin.get('type') != 'git' or not re.fullmatch('[0-9a-f]{40}', rev)
                or pin.get('subDir') or not re.fullmatch(r'[\w.-]+', pin['name'])
                or pin['name'] in ('.', '..')):
            continue
        package = packages/pin['name']
        lib = package/'.lake/build/lib/lean'
        for i, path in enumerate(lib.rglob('*.ilean')):
            if i % 128 == 0:
                runner.check(root)
            if path.resolve() != path.absolute() or not path.is_file():
                continue
            raw = path.read_bytes()
            if not pattern.search(raw):
                continue
            stem = path.relative_to(lib).with_suffix('')
            module = '.'.join(stem.parts)
            decls = json.loads(raw).get('decls', {})
            matches = wanted.keys() & decls.keys()
            if not matches:
                continue
            source = package/stem.with_suffix('.lean')
            files = dict(source=source, ilean=path, olean=path.with_suffix('.olean'))
            if any(not p.is_file() or p.resolve() != p.absolute() for p in files.values()):
                continue
            head = subprocess.check_output(['git','rev-parse','HEAD'], cwd=package).decode().strip()
            if head != rev or subprocess.check_output(
                    ['git','cat-file','blob',rev+':'+source.relative_to(package).as_posix()],
                    cwd=package) != source.read_bytes():
                raise ValueError('dependency parent source differs from manifest pin')
            spec = dict(module=module, **files, hashes={k:sha(p) for k,p in files.items()})
            bound, anchors = dependency_sources([spec])
            for name in matches:
                if tuple(name.split('.')) in anchors and name+'.congr_simp' not in decls:
                    owners[name].append(bound[0])
    unique = {n:v[0] for n,v in owners.items() if len(v) == 1}
    artifacts = {item['ilean']:item for item in unique.values()}
    ordered = sorted(artifacts.values(), key=lambda a: (a['module'], a['ilean']))
    return ordered, {n: (item['module'], wanted[n]) for n, item in unique.items()}


def freeze(before, edits, mapping, dependencies):
    # Do not add whole external namespaces to the regular family matcher.
    expected = prepare(before, edits, mapping)
    artifacts, parents = dependencies
    if not parents:
        return expected
    expected['dependency_artifacts'] = artifacts
    expected['dependency_policy'] = 'pinned-congr-simp-disappearance-v1'
    allowed = []
    for row in before:
        for decl in row['declarations']:
            key = decl['key']
            if key[-1:] != ['congr_simp'] or decl.get('theorem') is not True:
                continue
            parent = '.'.join(map(str, key[:-1]))
            if parent in parents and row['module'] in parents[parent][1] and all(
                    isinstance(k, str) and '.' not in k for k in key):
                allowed.append(dict(module=row['module'], key=key, source_key=key[:-1],
                                    command_id=None, family='congr_simp',
                                    dependency_module=parents[parent][0]))
    expected['dependency_disappearances'] = allowed
    return expected


def helper_lines(events):
    if events:
        yield ''
        yield '## Disappeared dependency helpers'
        for event in events:
            yield (f"- `{'.'.join(event['key'])}` in `{event['module']}` "
                   f"from `{event['dependency_module']}`")


def verify_copy(root, candidate, expected):
    for spec in expected.get('dependency_artifacts', []):
        for key, digest in spec['hashes'].items():
            path = candidate/Path(spec[key]).relative_to(root)
            if path.resolve() != path.absolute() or sha(path) != digest:
                raise ValueError('candidate dependency artifact changed')
    if expected.get('dependency_artifacts') and sha(root/'lake-manifest.json') != sha(candidate/'lake-manifest.json'):
        raise ValueError('candidate dependency manifest changed')
