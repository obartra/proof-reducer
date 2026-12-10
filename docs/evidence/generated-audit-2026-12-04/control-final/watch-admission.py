# Release export: machine-specific locations replaced with home/environment expressions.
"""One conditional PR G rerun; no erases or baseline/cone builds."""
import json, os, subprocess, time, sys
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
G = Path(__file__).parent
sys.path.insert(0, str(R))
from stage1.runtime import atomic, sha
policy = json.loads((G / 'block-policy.json').read_text())
name = 'nonvanishing-generated-A2'
original = json.loads((G / 'nonvanishing-generated-A1-spec.json').read_text())
spec = {**original, 'name': name, 'argv': list(original['argv'])}
spec['argv'][spec['argv'].index('--out') + 1] = str(G / name)
path = G / (name + '-spec.json')
if path.exists():
    raise RuntimeError('refuse to overwrite retry specification')
atomic(path, spec)
hashes = {p.name: sha(p) for p in (R / 'stage1').iterdir() if p.suffix in ('.py', '.lean')}
copy_required = 29560505344
threshold = copy_required + 500000000
cutoff = policy['deadline'] - policy['final_reserve_seconds'] - 3600
row = dict(status='waiting', pid=os.getpid(), started_at=time.time(), cutoff=cutoff, copy_required_bytes=copy_required, trigger_free_bytes=threshold, hard_floor_bytes=15000000000, source_hashes=hashes, project='nonvanishing', one_rerun_only=True, no_erases=True, baseline_builds=False, cone_builds=False)
while time.time() < cutoff:
    v = os.statvfs(G)
    free = v.f_bavail * v.f_frsize
    row.update(at=time.time(), free_bytes=free, minimum_free_bytes=min(row.get('minimum_free_bytes', free), free))
    if any((sha(R / 'stage1' / n) != digest for n, digest in hashes.items())):
        row.update(status='stopped', reason='runtime sources changed; no automatic launch')
        break
    comm = subprocess.check_output(['ps', '-axo', 'comm='], text=True).splitlines()
    active = [x for x in comm if Path(x.strip()).name in {'lean', 'lake', 'leanchecker', 'leanexport'}]
    row['other_compiler_processes'] = active
    if free > threshold and (not active):
        with (G / (name + '-supervisor.log')).open('xb') as log:
            p = subprocess.Popen(['/opt/homebrew/bin/python3.13', '-B', str(G / 'run-reference.py'), name], cwd=R, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        row.update(status='launched', child_pid=p.pid, child_session=os.getsid(p.pid), launched_at=time.time())
        atomic(G / 'admission-watch.json', row)
        print(json.dumps({k: v for k, v in row.items() if k != 'source_hashes'}), flush=True)
        while p.poll() is None:
            time.sleep(10)
        row.update(status='run-finished', exit_code=p.returncode, finished_at=time.time())
        break
    if free > 15000065536:
        atomic(G / 'admission-watch.json', row)
    print('PR G admission watch: ' + str(free) + ' B free; needs >' + str(threshold) + ' B before one conditional rerun; no heavy job launched.', flush=True)
    time.sleep(50)
else:
    row.update(status='expired', reason='no admission before final build/gate/report time reserve')
row.update(finished_at=time.time())
v = os.statvfs(G)
if v.f_bavail * v.f_frsize > 15000065536:
    atomic(G / 'admission-watch.json', row)
print(json.dumps({k: v for k, v in row.items() if k != 'source_hashes'}), flush=True)
