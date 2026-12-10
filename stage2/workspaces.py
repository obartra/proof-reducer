"""Erase only a stopped unpublished private workspace; preserve its records."""
import gzip, json, os, pathlib, shutil, time
from stage1.runtime import atomic


def reference_audit(candidate, protected):
    needles = {str(candidate.absolute()).encode(), str(candidate.resolve()).encode()}
    candidate = candidate.resolve(); overlap = max(map(len, needles))
    refs = []; setups = 0; size = 0
    for root in dict.fromkeys(pathlib.Path(p).resolve() for p in protected):
        if root == candidate or root.is_relative_to(candidate) or candidate.is_relative_to(root):
            raise ValueError('protected workspace overlaps cleanup candidate')
        for folder, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [d for d in dirs if d != '.git']
            parent = pathlib.Path(folder)
            for name in [*dirs, *files]:
                path = parent / name
                if path.is_symlink() and path.resolve().is_relative_to(candidate):
                    refs.append(dict(path=str(path), kind='link'))
            for name in files:
                path = parent / name
                if not name.endswith('.setup.json') or path.is_symlink():
                    continue
                setups += 1; tail = b''
                with path.open('rb') as stream:
                    while chunk := stream.read(1024 * 1024):
                        size += len(chunk); raw = tail + chunk
                        if any(needle in raw for needle in needles):
                            refs.append(dict(path=str(path), kind='setup')); break
                        tail = raw[-overlap:]
    return dict(setup_files=setups, scanned_bytes=size, references=refs)


def erase(trial, protected, quiescent):
    trial = pathlib.Path(trial); candidate = trial / 'candidate'
    state = json.loads((trial / 'status.json').read_text())
    if not state.get('finished') or state.get('published'):
        raise ValueError('cleanup requires a finished unpublished attempt')
    if candidate.is_symlink():
        raise ValueError('cleanup refuses linked workspace')
    if not candidate.exists():
        return None
    quiescent(trial)
    audit = reference_audit(candidate, protected)
    atomic(trial / 'cleanup-reference-audit.json', audit)
    if audit['references']:
        raise ValueError('kept setup state or link references failed workspace')
    before = shutil.disk_usage(trial).free
    preserved = trial / 'preserved-workspace-records'
    manifest = trial / 'workspace-erase-manifest.jsonl.gz'
    folders = []; removed = 0; kept = 0
    with gzip.open(manifest, 'wt') as out:
        for folder, dirs, files in os.walk(candidate, followlinks=False):
            parent = pathlib.Path(folder); folders.append(parent)
            for name in list(dirs):
                child = parent / name
                if child.is_symlink():
                    files.append(name); dirs.remove(name); continue
                if 'cache' in name.lower() or name.lower() in {'logs', 'receipts', 'provenance', 'evidence'}:
                    dest = preserved / child.relative_to(candidate)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists(): raise ValueError('preserved record collision')
                    os.rename(child, dest); dirs.remove(name); kept += 1
                    out.write(json.dumps(dict(path=str(child), action='preserved-directory', destination=str(dest))) + '\n')
            for name in files:
                child = parent / name; stat = child.lstat(); relative = child.relative_to(candidate)
                record = name.endswith(('.log', '.log.gz', '.trace')) or any(x in name.lower() for x in ('receipt', 'provenance', 'evidence', 'cache'))
                if record:
                    dest = preserved / relative; dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists(): raise ValueError('preserved record collision')
                    os.rename(child, dest); kept += 1; action = 'preserved-record'
                else:
                    child.unlink(); removed += 1; action = 'erased-private-workspace-payload'
                out.write(json.dumps(dict(path=str(relative), bytes=stat.st_size, inode=stat.st_ino, action=action)) + '\n')
        for folder in reversed(folders):
            if not any(folder.iterdir()): folder.rmdir()
    row = dict(at=time.time(), path=str(candidate), free_before=before,
               free_after=shutil.disk_usage(trial).free, removed_files=removed,
               preserved_entries=kept, manifest=str(manifest),
               scope='finished unpublished private workspace; records and caches retained; symlink targets never traversed')
    atomic(trial / 'workspace-cleaned.json', row)
    return row
