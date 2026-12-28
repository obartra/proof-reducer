"""Opt-in idle-aware workers, sampled between atomic native commands.

Set PROOF_REDUCER_IDLE_AWARE=1 to use one worker while someone uses the Mac.
PROOF_REDUCER_IDLE_MAX_WORKERS sets the count for an idle machine.
"""
import os,re,subprocess

def choose(*,idle_seconds,maximum=5,cpu_count=None):
    maximum=max(1,min(maximum,cpu_count or os.cpu_count() or 1))
    idle=idle_seconds is not None and idle_seconds>=600
    return {'workers':maximum if idle else 1,'maximum_workers':maximum,
        'hid_idle_seconds':idle_seconds,
        'reason':'HID idle at least 600 seconds' if idle else 'active or unknown HID state',
        'boundary':'before native command; a running atomic command is not interrupted'}

def sample_idle():
    try:
        raw=subprocess.check_output(['/usr/sbin/ioreg','-r','-c','IOHIDSystem','-d','1'],text=True,timeout=5)
        match=re.search(r'"HIDIdleTime"\s*=\s*(\d+)',raw)
        return int(match.group(1))/1e9 if match else None
    except (OSError,ValueError,subprocess.SubprocessError):return None

def current():
    """The idle limit, or None unless the user asked for one."""
    if os.getenv('PROOF_REDUCER_IDLE_AWARE')!='1':return None
    return choose(idle_seconds=sample_idle(),maximum=int(os.getenv('PROOF_REDUCER_IDLE_MAX_WORKERS','5')))

def apply():
    decision=current()
    if decision:os.environ['LEAN_NUM_THREADS']=str(decision['workers'])
    return decision
