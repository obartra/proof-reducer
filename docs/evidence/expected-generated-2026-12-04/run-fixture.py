# Release export: machine-specific locations replaced with home/environment expressions.
import fcntl, json, os, signal, subprocess, time, shutil, sys, hashlib
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-expected-generated')
F = Path(__file__).parent
sys.path.insert(0, str(R))
from stage1.runtime import process_tree_rss
name = sys.argv[1]
pin = sys.argv[2]
test = sys.argv[3:]
sources = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (R / 'stage1').iterdir() if p.suffix in ('.py', '.lean')}
(F / (name + '-sources.json')).write_text(json.dumps(sources, indent=2) + '\n')
lock = (F / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
free = lambda: shutil.disk_usage(str(__import__('pathlib').Path.home())).free
if free() <= 27150000000:
    raise RuntimeError('fixture admission: preserve15GBfloor+11GBreserve+128MiBstep budget and1GBouterstop margin')
env = dict(os.environ)
for k in ('ELAN_TOOLCHAIN', 'LEAN_PATH', 'LEAN_SYSROOT', 'STAGE1_DISPOSABLE_FIXTURE'):
    env.pop(k, None)
(F / 'native-temp').mkdir(exist_ok=True)
env.update(PATH=str(__import__('pathlib').Path.home()) + '/Documents/Codex/2026-11-30/new-chat/work/lean-' + pin + '-darwin_aarch64/bin:/opt/homebrew/bin:/usr/bin:/bin', STAGE1_FIXTURE_PIN='leanprover/lean4:v' + pin, STAGE1_FIXTURE_TIER='kernel', STAGE1_MIN_FREE_BYTES='15000000000', LEAN_NUM_THREADS='2', TMPDIR=str(F / 'native-temp'))
started = time.time()
row = {'name': name, 'started': started, 'free_before': free(), 'minimum_free': free(), 'peak_rss': 0, 'floor': 15000000000, 'stop': 27000000000, 'argv': ['/opt/homebrew/bin/python3.13', '-B', '-m', 'unittest', '-v', *test]}
with (F / (name + '.log')).open('wb') as log:
    p = subprocess.Popen(row['argv'], cwd=R, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    idle = subprocess.Popen(['/usr/bin/caffeinate', '-i', '-w', str(p.pid)])
    stopping = False
    while p.poll() is None:
        v = free()
        rss = process_tree_rss(os.getpid()) * 1024
        row.update(free=v, minimum_free=min(row['minimum_free'], v), peak_rss=max(row['peak_rss'], rss), elapsed=time.time() - started)
        if not stopping and (v <= 27000000000 or rss > 36 * 1024 ** 3 or time.time() - started > 300):
            row['stop_reason'] = {'sender': os.getpid(), 'child': p.pid, 'at': time.time(), 'free': v, 'rss': rss}
            p.send_signal(signal.SIGTERM)
            stopping = True
        (F / (name + '-job.json')).write_text(json.dumps(row, indent=2) + '\n')
        time.sleep(0.5)
    idle.wait(timeout=10)
row.update(exit_code=p.returncode, free_after=free(), wall_seconds=time.time() - started, sources_unchanged=all((hashlib.sha256((R / 'stage1' / n).read_bytes()).hexdigest() == v for n, v in sources.items())))
(F / (name + '-job.json')).write_text(json.dumps(row, indent=2) + '\n')
print(json.dumps(row))
raise SystemExit(p.returncode)
