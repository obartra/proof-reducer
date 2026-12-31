"""Remember which dependency files the kernel already checked on this machine.

Lean 4.34 and earlier check a target by replaying every module it imports. Most
belong to Mathlib and never change between the original and the reduced project.
This replays them once and records a hash of each compiled file. Another project
with the same files can use the record. One different byte means a new replay.

The project's own modules are never recorded. Every gate replays all of them.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path

from .native_helpers import run
from .runtime import atomic, sha

HELPER = Path(__file__).with_name('CheckedModules.lean')
POLICY = 'dependency-replay-record-v1'
# Records of whole Mathlib releases, made by the public workflow check-mathlib.yml.
PUBLISHED = Path(__file__).with_name('checked_mathlib')
PARTS = ('.olean', '.olean.server', '.olean.private')


def inspect(adapter, root, module, path):
    """Let Lean list the compiled file of each imported module, and constants with several copies.

    Also list the groups in which some copy differs from the one that Lean keeps:
    every module that has the constant, and the modules whose copy differs.
    """
    output = adapter.new_path('dependency-files')
    run(adapter, root, HELPER, lambda program:
        adapter.run(root, 'dependency-files', 'env', *path, *program, module, str(output)))
    data = json.loads(output.read_text())
    names = [name for name, _ in data['modules']]
    if len(set(names)) != len(names):
        raise ValueError('duplicate module in the dependency list')
    def named(group):
        return sorted(names[i] for i in group)
    return (dict(data['modules']), sorted(map(named, data['shared'])),
            sorted((named(row['modules']), named(row['other'])) for row in data['different']))


def fingerprint(files):
    """One digest for each module, over every file that Lean loads its contents from."""
    def digest(path):
        rows = [f'{part}:{sha(p)}' for part in PARTS if (p := Path(path).with_suffix('').with_name(Path(path).stem + part)).is_file()]
        if not rows or not rows[0].startswith('.olean:'):
            raise ValueError(f'compiled dependency missing: {path}')
        return hashlib.sha256('\n'.join(rows).encode()).hexdigest()
    with ThreadPoolExecutor(4) as pool:
        return dict(zip(files, pool.map(digest, files.values())))


def usable(record, wanted):
    """Whether this record covers exactly these files.

    Lean can store the same helper theorem in two modules, and a replay checks
    the copy that it keeps. So a smaller set must hold all copies or none.
    """
    known = record['modules']
    if any(known.get(name) != digest for name, digest in wanted.items()):
        return False
    return len(wanted) == len(known) or all(len(found := wanted.keys() & set(group)) in (0, len(group))
                                            for group in record['shared'])


def body_digest(record):
    return hashlib.sha256(json.dumps({k: v for k, v in record.items() if k != 'sha256'}, sort_keys=True).encode()).hexdigest()


def find(folder, compiler, wanted):
    for path in sorted(Path(folder).glob('*.json')):
        try:
            record = json.loads(path.read_text())
            if (record['policy'] == POLICY and record['compiler'] == compiler and record['sha256'] == body_digest(record)
                    and usable(record, wanted)):
                return path, record
        except (OSError, ValueError, KeyError, TypeError):
            continue  # A damaged record only costs a new replay.
    return None, None


def published(compiler, folder=None):
    """The published records for this version of Lean. Each one checked every copy of a shared theorem."""
    for path in sorted(Path(folder or PUBLISHED).glob('*.json.gz')):
        record = json.loads(gzip.decompress(path.read_bytes()))
        if record['policy'] != POLICY or record['sha256'] != body_digest(record) or record['shared']:
            raise ValueError(f'published record is damaged: {path.name}')
        if record['compiler'] == compiler:
            yield path, record


def coverage(digests, records):
    """How many of these files a published check covers, and which packages hold the others."""
    best, name, source = set(), None, None
    for path, record in records:
        same = {m for m, digest in digests.items() if record['modules'].get(m) == digest}
        if len(same) > len(best):
            best, name, source = same, path.name, record.get('source')
    others = Counter(m.split('.')[0] for m in digests.keys() - best)
    return dict(modules=len(digests), checked=len(best), record=name, source=source, trusted=dict(sorted(others.items())))


def store(folder, compiler, modules, shared, row):
    record = dict(policy=POLICY, compiler=compiler, modules=modules, shared=shared,
                  replay=row['replay'], marker=row['marker'])
    record['sha256'] = body_digest(record)
    Path(folder).mkdir(parents=True, exist_ok=True)
    atomic(Path(folder)/(record['sha256'][:24] + '.json'), record)
    return record
