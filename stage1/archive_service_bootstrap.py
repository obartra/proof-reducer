"""Small internal launchd entry point. Never creates an external mount path.

No compiler output, cache, checkpoint or log falls back to the internal disk.
Only launchd configuration/bootstrap lives internally. The OS log can show a
missing drive; all detailed service receipts remain on the verified volume.
"""
import argparse
import json
import os
from pathlib import Path
import plistlib
import shutil
import signal
import subprocess
import sys
import time

def mounted(cfg):
    mount=Path(cfg['environment']['STAGE1_EXTERNAL_VOLUME'])
    try:
        if mount.is_symlink()or mount.stat().st_dev==mount.parent.stat().st_dev:return False
        result=subprocess.run(['/usr/sbin/diskutil','info','-plist',str(mount)],capture_output=True,timeout=10)
        info=plistlib.loads(result.stdout)
        return result.returncode==0 and info.get('VolumeUUID')==cfg['environment']['STAGE1_EXTERNAL_UUID']and info.get('GlobalPermissionsEnabled')and info.get('MountPoint')==str(mount)
    except (OSError,ValueError,subprocess.SubprocessError):return False

def enabled_work(cfg):
    root=Path(cfg['root']);ctl=json.loads((root/'control.json').read_text())['enabled']
    if ctl.get('replay',False):return True
    jobs=json.loads(Path(cfg['queue_file']).read_text())if cfg.get('queue_file')else cfg.get('jobs',{})
    for name,path in jobs.items():
        if not ctl.get(name,False):continue
        jc=json.loads(Path(path).read_text());state=Path(jc['records'])/'service-state.json'
        phase=json.loads(state.read_text()).get('phase')if state.exists()else None
        if phase not in ('published','failed','aborted-canary','paused-time-admission'):return True
    return False

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);a=p.parse_args();cfg=json.loads(a.config.read_text());stopping=False;child=None
    def stop(*_):
        nonlocal stopping
        stopping=True
        if child is not None and child.poll()is None:child.terminate()
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    while not stopping:
        if not mounted(cfg):time.sleep(30);continue
        try:enabled=enabled_work(cfg)
        except(OSError,ValueError):enabled=False
        if not enabled:time.sleep(30);continue
        env=dict(os.environ,**cfg['environment'],PYTHONPATH=cfg['runtime'],PYTHONDONTWRITEBYTECODE='1',STAGE1_SCHEDULER_RSS_ROOT=str(os.getpid()))
        # caffeinate is a sibling tied to the supervisor PID, so launchd's
        # SIGTERM reaches the Python supervisor directly and it checkpoints
        # its separately-sessioned Lean children before exiting.
        root=Path(cfg['root']);mount=Path(cfg['environment']['STAGE1_EXTERNAL_VOLUME'])
        if not root.resolve().is_relative_to(mount.resolve())or root.stat().st_dev!=mount.stat().st_dev:raise RuntimeError('bootstrap output escapes external volume')
        if shutil.disk_usage(root).free<=71_000_000_000 or shutil.disk_usage(Path.home()).free<=26_000_000_000:time.sleep(60);continue
        # Capture coordinator startup failures too. launchd itself retains only
        # /dev/null paths, so an absent drive cannot create internal log output.
        with(root/'logs'/(str(time.time_ns())+'-scheduler.log')).open('xb')as log:
            child=subprocess.Popen([sys.executable,'-B','-m','stage1.archive_service','serve','--config',str(a.config)],env=env,cwd=root,stdout=log,stderr=subprocess.STDOUT)
            caffeine=subprocess.Popen(['/usr/bin/caffeinate','-is','-w',str(child.pid)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            code=child.wait();caffeine.wait(timeout=10)
        if stopping:break
        if code not in (0,75):
            # Unknown compiler/validation failures do not cause repeated work.
            # The scheduler normally latches individual failures in control.
            subprocess.run(['/usr/bin/logger','-t','proof-reducer-rh','persistent scheduler stopped unexpectedly; inspect external receipts'],check=False)
            while not stopping:time.sleep(30)
        else:time.sleep(60)

if __name__=='__main__':main()
