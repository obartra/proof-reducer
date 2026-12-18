# Release export: machine-specific locations replaced with home/environment expressions.
"""Bounded compiled-data measurement; no Lake or project compilation commands."""
import os
import fcntl, json, os, pathlib, shutil, signal, subprocess, sys, time
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
from stage1.runtime import process_tree_rss
G = pathlib.Path(os.environ.get('STAGE2_RUN_ROOT', str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205'))
START = time.time()
MIN = shutil.disk_usage(G).free
PEAK = 0
lock = (G / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

def execute(cmd, env, label, out=None, timeout=600):
    global MIN, PEAK
    assert shutil.disk_usage(G).free > 28000000000, 'disk admission'
    if (G / (label + '-receipt.json')).exists():
        label += '-retry-' + str(time.time_ns())
    log = G / (label + '.log')
    out = out or log
    with out.open('wb') as h, log.open('ab') as err:
        p = subprocess.Popen(cmd, cwd=R, env=env, stdout=h, stderr=err, start_new_session=True)
        started = time.time()
        reason = None
        next_log = started + 30
        while p.poll() is None:
            free = shutil.disk_usage(G).free
            rss = process_tree_rss(os.getpid()) * 1024
            MIN = min(MIN, free)
            PEAK = max(PEAK, rss)
            if time.time() >= next_log:
                print(label, 'elapsed', round(time.time() - started, 1), 'RSS', rss, 'free', free, flush=True)
                next_log = time.time() + 30
            if free <= 27000000000 or rss > 36 * 1024 ** 3 or out.stat().st_size > 2 * 1024 ** 3 or (time.time() - started > timeout):
                reason = dict(free=free, rss=rss, wall=time.time() - started)
                os.killpg(p.pid, signal.SIGTERM)
                break
            time.sleep(0.2)
        code = p.wait()
    row = dict(label=label, argv=cmd, exit_code=code, wall_seconds=time.time() - started, minimum_free=MIN, peak_rss=PEAK, stopped=reason)
    (G / (label + '-receipt.json')).write_text(json.dumps(row, indent=2) + '\n')
    if code or reason:
        raise RuntimeError(row)
    return row

def environment(version):
    t = pathlib.Path(__import__('os').environ.get('PROOF_REDUCER_TOOLCHAINS', str(__import__('pathlib').Path.home()) + '/proof-reducer/work')) / ('lean-' + version + '-darwin_aarch64')
    c = G / ('cache-' + version)
    c.mkdir(exist_ok=True)
    env = dict(os.environ)
    env.update(PATH=str(t / 'bin') + ':/opt/homebrew/bin:/usr/bin:/bin', LEAN_SYSROOT=str(t), LEAN_PATH=str(c), LEAN_NUM_THREADS='2')
    env.pop('ELAN_TOOLCHAIN', None)
    return (t, c, env)

def build(v):
    t, c, e = environment(v)
    (c / 'ProofReducer').mkdir(exist_ok=True)
    execute([str(t / 'bin/lean'), '--root=stage2/vendor', '-o', str(c / 'ProofReducer/Normalize.olean'), '-c', str(c / 'Normalize.c'), 'stage2/vendor/ProofReducer/Normalize.lean'], e, 'compile-normalize-' + v)
    execute([str(t / 'bin/lean'), '--root=stage2', '-o', str(c / 'Reader.olean'), '-c', str(c / 'Reader.c'), 'stage2/Reader.lean'], e, 'compile-reader-' + v)
    execute([str(t / 'bin/leanc'), '-O2', str(c / 'Reader.c'), str(c / 'Normalize.c'), '-o', str(c / 'reader')], e, 'link-reader-' + v)
    print('built reader', v, flush=True)

def batches(mods):
    batch = []
    size = 0
    for row in mods:
        stem = pathlib.Path(row['olean'])
        n = sum((p.stat().st_size for p in (stem, pathlib.Path(str(stem) + '.server'), pathlib.Path(str(stem) + '.private')) if p.exists()))
        if batch and (len(batch) >= 16 or size + n > 192 * 1024 ** 2):
            yield batch
            batch = []
            size = 0
        batch.append(row)
        size += n
    if batch:
        yield batch

def measure(project, kind='compiled', request=None):
    v = '4.35.0' if project == 'grh' else '4.34.1'
    t, c, e = environment(v)
    data = json.loads((G / project / 'input.json').read_text())
    mods = request or data['modules']
    folder = G / project / kind
    folder.mkdir(exist_ok=True)
    for i, batch in enumerate(batches(mods)):
        req = folder / f'{i:04d}-request.json'
        out = folder / f'{i:04d}.jsonl'
        label = project + '-' + kind + f'-{i:04d}'
        if (G / (label + '-receipt.json')).exists() and json.loads((G / (label + '-receipt.json')).read_text())['exit_code'] == 0:
            continue
        req.write_text(json.dumps({'modules': batch, 'raw': kind.startswith('alpha'), 'selected_only': kind != 'compiled'}) + '\n')
        execute([str(c / 'reader'), str(req)], e, label, out)
        if i % 10 == 0:
            print(project, kind, 'batch', i, 'modules', sum((len(x) for x in list(batches(mods))[:i + 1])), 'free', shutil.disk_usage(G).free, flush=True)
    print('complete', project, kind, 'wall', time.time() - START, 'peak', PEAK, 'minfree', MIN, flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'exec':
        execute(sys.argv[3:], dict(os.environ), sys.argv[2], timeout=3600)
    elif sys.argv[1] == 'build':
        build(sys.argv[2])
    else:
        measure(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'compiled', json.loads(pathlib.Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else None)
