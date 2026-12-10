"""Shared archive scheduling policy, independent of launchd and Lean."""
import datetime
import fcntl
import os
from pathlib import Path
import re
import subprocess
from zoneinfo import ZoneInfo

GIB=1024**3

def vnode_capacity():
    """Pinned mmap vnodes can exhaust macOS even with few open descriptors."""
    values=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.maxvnodes','kern.num_vnodes','kern.free_vnodes'],text=True,timeout=5).split()
    limit,allocated,free=map(int,values)
    return dict(limit=limit,allocated=allocated,reusable=free,free=free+max(0,limit-allocated))

def vnode_admitted(free,context):
    # Distinct APFS clones have distinct vnodes. Include directory/search
    # overhead and leave room for the OS and the existing replay workers.
    return free > 30_000 + int(context*1.5)

def idle_seconds():
    result=subprocess.run(['/usr/sbin/ioreg','-c','IOHIDSystem'],capture_output=True,text=True,timeout=10,check=True)
    match=re.search(r'"HIDIdleTime"\s*=\s*(\d+)',result.stdout)
    if not match:raise ValueError('HIDIdleTime unavailable; active policy required')
    return int(match[1])/1e9

def policy_workers(idle,now=None):
    return policy_decision(idle,now)['workers']

def policy_decision(idle,now=None):
    now=now or datetime.datetime.now(ZoneInfo('Europe/Madrid'))
    night=1<=now.hour<8
    hid_idle=idle is not None and idle>=600
    # One replay worker plus two independent candidates while active. Idle
    # capacity reserves two replay slots before admitting candidate work.
    return dict(workers=4 if night or hid_idle else 3,
                reason='overnight'if night else'HID idle'if hid_idle else'active',
                local_time=now.isoformat(),timezone='Europe/Madrid',
                hid_idle_seconds=idle,replay_floor=2 if night or hid_idle else 1)

def replay_priority(limit,enabled=True,candidates=True):
    if limit not in (3,4):raise ValueError('invalid fair worker budget')
    return (2 if candidates else 4)if enabled and limit==4 else 1 if enabled else 0

def replay_capacity(limit,enabled,candidate_reserves):
    floor=replay_priority(limit,enabled,bool(candidate_reserves))
    if not enabled or limit!=4:return floor
    spare=max(floor,limit-min(2,len(candidate_reserves)))
    memory_slots=int((33.5*GIB-.5*GIB-sum(candidate_reserves))/(7.25*GIB))
    return max(floor,min(spare,memory_slots))

def replay_eta_seconds(remaining,worker_seconds_per_module,mix):
    wall=mix.get('wall_seconds',0);allocated=mix.get('replay_worker_seconds',0)
    if wall<3600 or allocated<=0:return None
    return remaining*worker_seconds_per_module/(allocated/wall)

def candidate_reserve(phase,context):
    # Unlike the former 28 GiB blanket reservation, these distinguish the
    # measured source compiler, stock replay and target-audit working sets.
    if phase=='build':return min(26.5*GIB,2*GIB+context*220_000)
    if phase=='replay':return min(19*GIB,2*GIB+context*85_000)
    if phase=='profile':return min(28*GIB,2*GIB+context*85_000)
    return dict(emit=2,prepare=4,inventory=4,audit=18.5).get(phase,2)*GIB

def build_reserve(config,module):
    estimated=candidate_reserve('build',config['context_counts'][module])
    measured=config.get('module_build_reserves',{}).get(module)
    if measured is None:return estimated
    if not isinstance(measured,(int,float))or isinstance(measured,bool)or measured<2*GIB:
        raise ValueError('invalid measured compiler reserve')
    return min(estimated,measured)

def candidate_slots(limit,replay_workers,running,ready):
    """Reserve replay first; return admissible independent candidates in order."""
    if not 0<=replay_workers<=limit:raise ValueError('replay exceeds worker budget')
    available=limit-replay_workers-len(running)
    memory=33.5*GIB-.5*GIB-replay_workers*7.25*GIB-sum(running.values())
    accepted=[]
    for name,reserve in ready:
        if available>0 and reserve<=memory:
            accepted.append(name);available-=1;memory-=reserve
    return accepted

def rss_action(resident,candidates):
    if resident>=34*GIB:return 'stop all below hard limit'
    if resident>=32.5*GIB and candidates:return 'candidate yields to replay'
    return None

def descendant_groups(root,rows):
    """Only session groups whose leaders are owned descendants may be stopped."""
    owned={root}
    while True:
        more={pid for pid,parent,group in rows if parent in owned}
        if more<=owned:break
        owned.update(more)
    parent_groups={group for pid,parent,group in rows if pid==root}
    return {group for pid,parent,group in rows if pid in owned and pid!=root and group in owned and group not in parent_groups}

def job_claims(config,phase):
    claims=[Path(config[k]).resolve()for k in ('workspace','records')]
    if phase=='publish':claims.extend(Path(config[k]).resolve()for k in ('publication','current_alias'))
    return claims

def claims_overlap(a,b):
    return any(x==y or x in y.parents or y in x.parents for x in a for y in b)

def failure_window(attempts,total):
    """Strictly more than 1%, both canary and subsequent disjoint 5% windows."""
    import math
    canary=max(1,math.ceil(total*.02));width=max(1,math.ceil(total*.05))
    count=len(attempts)
    if count<=canary:start,end=0,canary
    else:start=canary+((count-canary-1)//width)*width;end=min(total,start+width)
    failed=sum(not x for x in attempts[start:count])
    # Evaluate against the completed portion. One early compiler failure must
    # not spend the rest of a large window before stopping an unsafe plan.
    observed=count-start
    return dict(abort=bool(observed and failed/observed>.01),failures=failed,observed=observed,
                start=start,end=end,canary=count<=canary,canary_modules=canary)

def heavy_lock(inherited=None):
    path=Path(os.environ['STAGE1_EXTERNAL_VOLUME'])/'stage2-runs/fold-s2-1205/heavy.lock'
    if inherited is None:return path.open('a'),False
    # The scheduler passes its open-file description, retaining the exclusive
    # flock while either child runs. Never unlock that description in a child.
    st=os.fstat(inherited);expected=path.stat()
    if (st.st_dev,st.st_ino)!=(expected.st_dev,expected.st_ino):raise ValueError('wrong scheduler lock descriptor')
    fcntl.flock(inherited,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return os.fdopen(os.dup(inherited),'a'),True
