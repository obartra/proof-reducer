"""Opt-in idle-aware workers, sampled between atomic native commands."""
import datetime,os,re,subprocess
from zoneinfo import ZoneInfo

def choose(*,idle_seconds,now=None,maximum=5,cpu_count=None):
    now=now or datetime.datetime.now(datetime.timezone.utc)
    local=now.astimezone(ZoneInfo('Europe/Madrid'))
    maximum=max(1,min(maximum,cpu_count or os.cpu_count() or 1))
    night=1<=local.hour<8
    idle=idle_seconds is not None and idle_seconds>=600
    return {'workers':maximum if night or idle else 1,'maximum_workers':maximum,
        'hid_idle_seconds':idle_seconds,'madrid_time':local.isoformat(),
        'reason':'Madrid 01:00–08:00' if night else 'HID idle at least 600 seconds' if idle else 'active or unknown HID state',
        'boundary':'before native command; a running atomic command is not interrupted'}

def sample_idle():
    try:
        raw=subprocess.check_output(['/usr/sbin/ioreg','-r','-c','IOHIDSystem','-d','1'],text=True,timeout=5)
        match=re.search(r'"HIDIdleTime"\s*=\s*(\d+)',raw)
        return int(match.group(1))/1e9 if match else None
    except (OSError,ValueError,subprocess.SubprocessError):return None

def apply():
    if os.getenv('PROOF_REDUCER_IDLE_AWARE')!='1':return None
    decision=choose(idle_seconds=sample_idle(),maximum=int(os.getenv('PROOF_REDUCER_IDLE_MAX_WORKERS','5')))
    os.environ['LEAN_NUM_THREADS']=str(decision['workers'])
    return decision
