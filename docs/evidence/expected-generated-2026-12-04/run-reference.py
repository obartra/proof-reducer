# Release export: machine-specific locations replaced with home/environment expressions.
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
REPO = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-expected-generated')
F = Path(__file__).parent
sys.path.insert(0, str(REPO))
from stage1.runtime import atomic, process_tree_rss, sha
name = sys.argv[1]
spec = json.loads((F / (name + '-spec.json')).read_text())
policy = json.loads((F / 'block-policy.json').read_text())
lock = (F / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
seconds = min(spec['max_seconds'], int(policy['deadline'] - time.time() - policy.get('final_reserve_seconds', 900)))
if seconds <= 0:
    raise RuntimeError('eight-hour deadline reached')
argv = spec['argv']
argv[argv.index('--max-seconds') + 1] = str(seconds)
if spec.get('class_a_reserve_seconds'):
    argv += ['--class-a-seconds', str(min(seconds, max(spec.get('class_a_min_seconds', 1), seconds - spec['class_a_reserve_seconds'])))]
env = dict(os.environ)
for k in ('ELAN_TOOLCHAIN', 'LEAN_PATH', 'LEAN_SYSROOT', 'VIRTUAL_ENV', 'STAGE1_DISPOSABLE_FIXTURE'):
    env.pop(k, None)
env.update(PATH=str(__import__('pathlib').Path.home()) + '/Documents/Codex/2026-11-30/new-chat/work/lean-' + spec['version'] + '-darwin_aarch64/bin:/opt/homebrew/bin:/usr/bin:/bin', LEAN_NUM_THREADS=str(spec.get('lean_threads', 2)), STAGE1_MIN_FREE_BYTES='15000000000', GIT_CONFIG_GLOBAL='/dev/null', STAGE1_STREAM_CACHE=str(__import__('pathlib').Path.home()) + '/stage1-runs/overnight-1201/native-helper-cache')

def free():
    v = os.statvfs(F)
    return v.f_bavail * v.f_frsize
startup_free = free()
startup_admission = dict(at=time.time(), free_bytes=startup_free, required_bytes=27150000000, shortfall_bytes=max(0, 27150000000 - startup_free + 1), admitted=startup_free > 27150000000, basis='metadata-only startup; every copy/build/export still has independent floor+shutdown+growth admission')
if startup_free > 15000065536:
    atomic(F / (name + '-startup-admission.json'), startup_admission)
if not startup_admission['admitted']:
    raise RuntimeError('startup disk admission refused: ' + json.dumps(startup_admission))
snapshot = F / (name + '-source-snapshot')
snapshot.mkdir()
hashes = {}
for p in (REPO / 'stage1').iterdir():
    if p.suffix in ('.py', '.lean'):
        data = p.read_bytes()
        hashes[p.name] = hashlib.sha256(data).hexdigest()
        (snapshot / p.name).write_bytes(data)
started = time.time()
state = dict(source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(), lean_threads=spec.get('lean_threads', 2), controller_sha256=sha(Path(__file__)), name=name, status='starting', started_at=started, argv=argv, free_before=free(), minimum_free_bytes=free(), peak_rss_bytes=0, cost_usd=0, baseline_builds=False, hard_floor_bytes=15000000000, supervisor_stop_bytes=27000000000, shutdown_reserve_bytes=11000000000, source_hashes=hashes)
atomic(F / (name + '-source-reference.json'), dict(hashes=hashes, snapshot=str(snapshot)))
received = []
child = None
stopping = False

def stop(signum, frame):
    received.append(dict(signal=signum, at=time.time(), sender='unknown'))
    if child and child.poll() is None:
        child.send_signal(signal.SIGTERM)
signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)
with (F / (name + '.log')).open('wb') as log:
    child = subprocess.Popen(argv, cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    state.update(status='running', pid=child.pid, supervisor_pid=os.getpid())
    idle = subprocess.Popen(['/usr/bin/caffeinate', '-i', '-w', str(child.pid)])
    next_log = started
    while child.poll() is None:
        f = free()
        rss = process_tree_rss(os.getpid()) * 1024
        wall = time.time() - started
        state.update(free_bytes=f, minimum_free_bytes=min(state['minimum_free_bytes'], f), peak_rss_bytes=max(state['peak_rss_bytes'], rss), wall_seconds=wall, received_signals=received)
        if not stopping and (f <= 27000000000 or rss > 36 * 1024 ** 3 or wall > seconds + 45):
            state['stop_reason'] = dict(free_bytes=f, rss_bytes=rss, wall_seconds=wall, at=time.time(), sender=os.getpid(), signal=signal.SIGTERM)
            child.send_signal(signal.SIGTERM)
            stopping = True
        atomic(F / (name + '-job.json'), state)
        if time.time() >= next_log:
            with (REPO / 'docs/WORKLOG-2026-12-04-PR-F.md').open('a') as journal:
                journal.write('\nPR F ' + time.strftime('%Y-%m-%d %H:%M:%S %Z') + ': ' + name + ' reference prune active; free ' + str(f) + ' B, peak owned RSS ' + str(state['peak_rss_bytes']) + ' B. Internal admission checks and shutdown reserve enabled. No baseline build.\n')
            next_log = time.time() + 3600
        time.sleep(0.5)
    idle.wait(timeout=10)
state.update(status='done' if child.returncode == 0 else 'failed', exit_code=child.returncode, free_after=free(), wall_seconds=time.time() - started, received_signals=received, runtime_sources_unchanged=all((sha(REPO / 'stage1' / n) == v for n, v in hashes.items())))
atomic(F / (name + '-job.json'), state)
print(json.dumps({k: v for k, v in state.items() if k not in ('argv', 'source_hashes')}))
raise SystemExit(child.returncode)
