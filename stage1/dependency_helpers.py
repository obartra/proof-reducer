"""Freeze exact, dependency-owned theorem occurrences before merged builds."""
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess

from .dependency_setup import package_state
from .generated_inventory import dependency_helper, dependency_sources, hidden_helper, prepare
from .ilean import read as read_ilean
from .runtime import sha


def candidates(mapping):
    """Only unmapped baseline helper lemmas without an authored range.

    Lean derives congruence and equation lemmas from an imported definition.
    """
    result = defaultdict(lambda: (set(), set()))
    authored = {a for c in mapping['commands'] for a in c['anchors']}
    for row in mapping['records']:
        key = tuple(row['key'])
        helper = dependency_helper(key, row['module'])
        if helper is None:
            continue
        name = '.'.join(map(str, key))
        if row.get('command_id') is not None or name in authored:
            continue
        evidence = mapping['ilean_evidence'].get(row['module'])
        if not evidence:
            continue
        path = Path(evidence['path'])
        if sha(path) != evidence['sha256']:
            raise ValueError('root declaration evidence changed')
        if name not in read_ilean(path, row['module'])['decls']:
            modules, families = result['.'.join(helper[0])]
            modules.add(row['module'])
            families.add(helper[1])
    return result


def written_names(mapping):
    """Names that look like a hidden helper, but that the project can have written itself.

    They stay exact. So does a name without evidence that nobody wrote it.
    """
    written, decls = {a for c in mapping['commands'] for a in c['anchors']}, {}
    result = set()
    for row in mapping['records']:
        key, module = tuple(row['key']), row['module']
        if hidden_helper(key, module) is None:
            continue
        evidence = mapping['ilean_evidence'].get(module)
        if evidence and module not in decls:
            if sha(Path(evidence['path'])) != evidence['sha256']:
                raise ValueError('root declaration evidence changed')
            decls[module] = read_ilean(Path(evidence['path']), module)['decls']
        name = '.'.join(map(str, key))
        if name in written or not evidence or name in decls[module]:
            result.add(key)
    return sorted(result, key=repr)


def source_check(root, pins, setup):
    """Match a dependency source to its pin, or to the changes its setup recorded."""
    recorded = None

    def check(name, package, rev, source):
        nonlocal recorded
        path = source.relative_to(package).as_posix()
        blob = subprocess.run(['git','cat-file','blob',rev+':'+path], cwd=package, capture_output=True)
        if blob.returncode == 0 and blob.stdout == source.read_bytes():
            return True
        if setup is None:
            return False
        if recorded is None:
            state = package_state(root, pins)
            if state['sha256'] != setup:
                raise ValueError('Dependency sources differ from the recorded lake update')
            recorded = {p['name']: dict(p['added']) for p in state['packages']}
        # The recorded diff covers a tracked file. A new file needs its own hash,
        # so an ignored file never qualifies.
        return blob.returncode == 0 or recorded[name].get(path) == sha(source)
    return check


def discover(root, packages, mapping, runner, setup=None):
    return *pinned_parents(root, packages, mapping, runner, setup), written_names(mapping)


def pinned_parents(root, packages, mapping, runner, setup):
    wanted = candidates(mapping)
    manifest = root/'lake-manifest.json'
    if not wanted or not manifest.is_file():
        return [], {}
    pins = json.loads(manifest.read_bytes())
    if not packages.resolve().is_relative_to(root.resolve()):
        raise ValueError('dependency package directory escapes project')
    if (root/pins.get('packagesDir', '.lake/packages')).resolve() != packages.resolve():
        raise ValueError('dependency package directory differs')
    authentic = source_check(root, pins, setup)
    owners = defaultdict(list)
    # Only parsed declaration selections with independently verified spelling
    # can grant authority. Parsing keeps the cost independent of the helper count.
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
            stem = path.relative_to(lib).with_suffix('')
            module = '.'.join(stem.parts)
            decls = json.loads(path.read_bytes()).get('decls', {})
            matches = wanted.keys() & decls.keys()
            if not matches:
                continue
            source = package/stem.with_suffix('.lean')
            files = dict(source=source, ilean=path, olean=path.with_suffix('.olean'))
            if any(not p.is_file() or p.resolve() != p.absolute() for p in files.values()):
                continue
            head = subprocess.check_output(['git','rev-parse','HEAD'], cwd=package).decode().strip()
            if head != rev or not authentic(pin['name'], package, rev, source):
                raise ValueError('dependency parent source differs from manifest pin')
            spec = dict(module=module, **files, hashes={k:sha(p) for k,p in files.items()})
            bound, anchors = dependency_sources([spec])
            for name in matches:
                if tuple(name.split('.')) in anchors and not any(
                        f'{name}.{family}' in decls for family in wanted[name][1]):
                    owners[name].append(bound[0])
    unique = {n:v[0] for n,v in owners.items() if len(v) == 1}
    artifacts = {item['ilean']:item for item in unique.values()}
    ordered = sorted(artifacts.values(), key=lambda a: (a['module'], a['ilean']))
    return ordered, {n: (item['module'], wanted[n][0]) for n, item in unique.items()}


def freeze(before, edits, mapping, dependencies):
    # Do not add whole external namespaces to the regular family matcher.
    expected = prepare(before, edits, mapping)
    artifacts, parents, written = dependencies
    expected['written_helper_names'] = [list(key) for key in written]
    if not parents:
        return expected
    expected['dependency_artifacts'] = artifacts
    expected['dependency_policy'] = 'pinned-helper-lemma-disappearance-v2'
    allowed = []
    for row in before:
        for decl in row['declarations']:
            key = decl['key']
            helper = dependency_helper(key, row['module'])
            if helper is None or decl.get('theorem') is not True:
                continue
            parent = '.'.join(helper[0])
            if parent in parents and row['module'] in parents[parent][1]:
                allowed.append(dict(module=row['module'], key=key, source_key=list(helper[0]),
                                    command_id=None, family=helper[1],
                                    dependency_module=parents[parent][0]))
    expected['dependency_disappearances'] = allowed
    return expected


def helper_lines(events):
    if events:
        yield ''
        yield '## Dependency helper changes'
        for event in events:
            yield (f"- {event['kind']} `{'.'.join(map(str, event['key']))}` in `{event['module']}` "
                   f"from `{event['dependency_module']}`")


def verify_copy(root, candidate, expected):
    for spec in expected.get('dependency_artifacts', []):
        for key, digest in spec['hashes'].items():
            path = candidate/Path(spec[key]).relative_to(root)
            # A quick run links the original's own dependency folder.
            if path.resolve() not in (path.absolute(), Path(spec[key]).resolve()) or sha(path) != digest:
                raise ValueError('candidate dependency artifact changed')
    if expected.get('dependency_artifacts') and sha(root/'lake-manifest.json') != sha(candidate/'lake-manifest.json'):
        raise ValueError('candidate dependency manifest changed')
