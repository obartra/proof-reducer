# Release export: machine-specific locations replaced with home/environment expressions.
import json, os, time
from pathlib import Path
G = Path(__file__).parent
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated-audit')
policy = json.loads((G / 'block-policy.json').read_text())
next_log = policy['start'] + 3600
while next_log < time.time() - 30:
    next_log += 3600
for _ in range(72):
    time.sleep(50)
    row = json.loads((G / 'admission-watch.json').read_text())
    v = os.statvfs(G)
    free = v.f_bavail * v.f_frsize
    print(time.strftime('%H:%M:%S UTC', time.gmtime()) + ' — PR G ' + row['status'] + '; host free ' + str(round(free / 1000000000.0, 3)) + ' GB; rerun trigger >30.061 GB; no erases.', flush=True)
    if time.time() >= next_log and free > 15000065536:
        with (R / 'docs/WORKLOG-2026-12-04-PR-G.md').open('a') as f:
            f.write('\n' + time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()) + ': admission watch ' + row['status'] + '; host free ' + str(free) + 'B; observed watch minimum ' + str(row['minimum_free_bytes']) + 'B. No new erases or baseline/cone builds. Conditional one A2 run remains guarded by disk, wall and36GiB RSS limits.\n')
        next_log += 3600
    if row['status'] != 'waiting':
        break
