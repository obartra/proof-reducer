# Release export: machine-specific locations replaced with home/environment expressions.
import json, os, signal, subprocess, sys, time, fcntl, shutil
from pathlib import Path
G = Path(__file__).parent
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
sys.path.insert(0, str(R))
from stage1.runtime import process_tree_rss
name = sys.argv[1]
cmd = sys.argv[2:]
lock = (G / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
free = lambda: shutil.disk_usage(G).free
if free() < 27150000000:
    raise RuntimeError('metadata admission refused')
row = dict(argv=cmd, started=time.time(), minimum_free=free(), free_before=free(), peak_rss=0, status='running')
with (G / (name + '.log')).open('wb') as log:
    p = subprocess.Popen(cmd, cwd=R, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    while p.poll() is None:
        f = free()
        rss = process_tree_rss(os.getpid()) * 1024
        row.update(free=f, minimum_free=min(f, row['minimum_free']), peak_rss=max(rss, row['peak_rss']), wall_seconds=time.time() - row['started'])
        if f <= 27000000000 or rss > 36 * 1024 ** 3 or row['wall_seconds'] > 1200:
            row['stopped'] = dict(free=f, rss=rss, at=time.time(), sender=os.getpid())
            p.send_signal(signal.SIGTERM)
        (G / (name + '-job.json')).write_text(json.dumps(row, indent=2) + '\n')
        time.sleep(0.5)
row.update(exit_code=p.returncode, status='done', free_after=free(), wall_seconds=time.time() - row['started'])
(G / (name + '-job.json')).write_text(json.dumps(row, indent=2) + '\n')
print(json.dumps(row))
raise SystemExit(p.returncode)
