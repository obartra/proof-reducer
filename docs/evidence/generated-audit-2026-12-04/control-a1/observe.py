import json,time,sys
from pathlib import Path
f=Path(__file__).parent;n=sys.argv[1];r=f/n;last=0
for _ in range(72):
 time.sleep(50);j=json.loads((f/(n+'-job.json')).read_text());print(n+': '+j['status']+', '+str(round(j['wall_seconds']/60,1))+' min; free '+str(round(j.get('free_after',j.get('free_bytes',0))/1e9,2))+' GB; peak RSS '+str(round(j['peak_rss_bytes']/1e9,2))+' GB.',flush=True)
 trials=r/'trial-summary.json'
 if trials.exists():
  rows=json.loads(trials.read_text())
  if len(rows)!=last:print('New completed trials: '+str([(x['number'],x.get('commands'),x.get('passed'),x.get('reason','')[:250]) for x in rows[last:]]),flush=True);last=len(rows)
 if j['status']!='running':break
