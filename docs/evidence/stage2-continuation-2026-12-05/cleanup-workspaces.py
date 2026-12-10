# Release export: machine-specific locations replaced with home/environment expressions.
import pathlib, os, json, time, shutil, gzip, re, fcntl, subprocess, hashlib
from stage1.runtime import atomic
G = pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage2-runs/fold-s2-1205')
OUT = G.parent / 'continue-s2-1205'
lock = (G / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
trials = []
published = []
for project in ('nonvanishing', 'grh'):
    for s in sorted((G / project).glob('*/status.json')):
        x = json.loads(s.read_text())
        c = s.parent / 'candidate'
        if x.get('published'):
            published.append(c.resolve())
        elif x.get('finished'):
            trials.append((s.parent, c))
        else:
            raise RuntimeError('unfinished attempt: ' + str(s))
protected = list(dict.fromkeys([*published, *[p.resolve() for p in pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs').glob('*-current')]]))
for name in ('grh-m1-recovered', 'nonvanishing-m1'):
    p = pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs/overnight-1201') / name
    if p.exists():
        protected.append(p.resolve())
failed = {str(c): t for t, c in trials if c.exists()}
prefix = str(G).encode() + b'/'
refs = []
setups = 0
links = 0
scanned_bytes = 0
nextnote = time.time() + 40
for root in protected:
    for folder, dirs, files in os.walk(root, followlinks=False):
        parent = pathlib.Path(folder)
        dirs[:] = [d for d in dirs if d != '.git']
        for name in [*dirs, *files]:
            p = parent / name
            if p.is_symlink():
                links += 1
                target = str(p.resolve())
                for c in failed:
                    if target == c or target.startswith(c + '/'):
                        refs.append(dict(path=str(p), target=target, kind='link'))
        for name in files:
            if not name.endswith('.setup.json'):
                continue
            p = parent / name
            if p.is_symlink():
                continue
            setups += 1
            tail = b''
            with p.open('rb') as f:
                while (chunk := f.read(1024 * 1024)):
                    scanned_bytes += len(chunk)
                    raw = tail + chunk
                    at = raw.find(prefix)
                    while at >= 0:
                        end = at + len(prefix)
                        parts = raw[end:end + 512].split(b'/')
                        if len(parts) >= 3:
                            candidate = str(G) + '/' + parts[0].decode(errors='replace') + '/' + parts[1].decode(errors='replace') + '/candidate'
                            if parts[2].startswith(b'candidate') and candidate in failed:
                                refs.append(dict(path=str(p), target=candidate, kind='setup'))
                        at = raw.find(prefix, at + len(prefix))
                    tail = raw[-1024:]
            if time.time() > nextnote:
                print(json.dumps(dict(phase='protected-reference audit', setups=setups, bytes=scanned_bytes, free=shutil.disk_usage(G).free)), flush=True)
                nextnote = time.time() + 40
atomic(OUT / 'cleanup-reference-audit.json', dict(at=time.time(), protected_roots=list(map(str, protected)), setup_files=setups, setup_bytes=scanned_bytes, symlinks=links, failed_references=refs))
if refs:
    raise RuntimeError('protected reference into unpublished attempt: ' + json.dumps(refs[:10]))
for line in subprocess.check_output(['ps', '-axo', 'pid=,comm='], text=True).splitlines():
    fields = line.strip().split(None, 1)
    if len(fields) != 2 or pathlib.Path(fields[1]).name not in {'lean', 'lake', 'leanchecker', 'leanexport', 'leanc', 'clang', 'clang++', 'cc', 'c++', 'ld', 'ar', 'ranlib'}:
        continue
    probe = subprocess.run(['/usr/sbin/lsof', '-a', '-p', fields[0], '-d', 'cwd', '-Fn'], capture_output=True, text=True)
    for cwd in [s[1:] for s in probe.stdout.splitlines() if s.startswith('n/')]:
        if any((pathlib.Path(cwd).is_relative_to(c) for _, c in trials)):
            raise RuntimeError('owned compiler still active: ' + line)
ledger = []
for trial, candidate in trials:
    state = json.loads((trial / 'status.json').read_text())
    assert state.get('finished') and (not state.get('published'))
    free_before = shutil.disk_usage(G).free
    if not candidate.exists():
        row = dict(at=time.time(), trial=str(trial), candidate=str(candidate), action='already absent', free_before=free_before, free_after=shutil.disk_usage(G).free, erased_files=0)
        ledger.append(row)
        print(json.dumps(row), flush=True)
        continue
    assert not candidate.is_symlink() and candidate.resolve() == candidate
    assert not any((p == candidate or p.is_relative_to(candidate) or candidate.is_relative_to(p) for p in protected))
    assert free_before > 15100000000
    preserved = trial / 'preserved-workspace-records'
    manifest = OUT / (trial.parent.name + '-' + trial.name + '-erase-manifest.jsonl.gz')
    erased = 0
    kept = 0
    logical = 0
    directories = []
    with gzip.open(manifest, 'wt') as out:
        for folder, dirs, files in os.walk(candidate, followlinks=False):
            parent = pathlib.Path(folder)
            directories.append(parent)
            for name in list(dirs):
                child = parent / name
                if child.is_symlink():
                    files.append(name)
                    dirs.remove(name)
                    continue
                if 'cache' in name.lower() or name.lower() in {'logs', 'receipts', 'provenance', 'evidence'}:
                    dest = preserved / child.relative_to(candidate)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    assert not dest.exists()
                    os.rename(child, dest)
                    dirs.remove(name)
                    kept += 1
                    out.write(json.dumps(dict(path=str(child), action='preserved-directory', destination=str(dest))) + '\n')
            for name in files:
                child = parent / name
                rel = child.relative_to(candidate)
                st = child.lstat()
                record = name.endswith(('.log', '.log.gz', '.trace')) or any((s in name.lower() for s in ('receipt', 'provenance', 'evidence', 'cache')))
                if record:
                    dest = preserved / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    assert not dest.exists()
                    os.rename(child, dest)
                    kept += 1
                    action = 'preserved-record'
                else:
                    child.unlink()
                    erased += 1
                    logical += st.st_size
                    action = 'erased-private-workspace-payload'
                out.write(json.dumps(dict(path=str(rel), bytes=st.st_size, inode=st.st_ino, mtime_ns=st.st_mtime_ns, action=action)) + '\n')
        for folder in reversed(directories):
            if not any(folder.iterdir()):
                folder.rmdir()
    row = dict(at=time.time(), trial=str(trial), candidate=str(candidate), action='erased-private-candidate-workspace', free_before=free_before, free_after=shutil.disk_usage(G).free, erased_files=erased, logical_bytes_unlinked=logical, preserved_entries=kept, preserved_records=str(preserved), erase_manifest=str(manifest), scope='finished unpublished private workspace including private dependency clones; no shared cache or symlink target traversed')
    atomic(trial / 'workspace-cleaned.json', row)
    ledger.append(row)
    atomic(OUT / 'workspace-cleanup-ledger.json', ledger)
    print(json.dumps(row), flush=True)
atomic(OUT / 'workspace-cleanup-ledger.json', ledger)
print(json.dumps(dict(complete=True, attempts=len(trials), free_after=shutil.disk_usage(G).free)), flush=True)
