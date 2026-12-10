import json,time,sys
from pathlib import Path
p=Path(__file__).parent;n=sys.argv[1];r=p/n;seen=0
for _ in range(72):
 time.sleep(50)
 j=json.loads((p/(n+'-job.json')).read_text())
 logs=list((r/'evidence').glob('*.log'))
 latest=max(logs,key=lambda x:x.stat().st_mtime).name if logs else 'preflight'
 built=max((f.read_text(errors='replace').count('] Built ') for f in (r/'evidence').glob('*-build-closure.log')),default=0)
 print(f"{n}: {j['status']}; {j['wall_seconds']/60:.1f} min; {built} modules compiled; free {j.get('free_after',j.get('free_bytes',0))/1e9:.2f} GB; peak RSS {j['peak_rss_bytes']/1024**3:.2f} GiB; latest {latest}",flush=True)
 trial=r/'trial-summary.json'
 if trial.exists():
  rows=json.loads(trial.read_text())
  if len(rows)>seen:
   print('Completed trials: '+str([{k:x.get(k) for k in ('number','commands','passed','full_gate','reason')} for x in rows[seen:]]),flush=True);seen=len(rows)
 if j['status']!='running':break
