"""Serial unattended validation queue; status files, no model-side polling."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from .runtime import atomic
from .v01 import external_environment


def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True)
    p.add_argument('operation',choices=['run','status','stop'])
    a=p.parse_args(argv);cfg=json.loads(a.config.read_text());root=Path(cfg['root'])
    external_environment(root)
    status=root/'service-status.json'; control=root/'service-control.json'
    if a.operation=='status':
        print(status.read_text() if status.exists() else 'not started');return
    if a.operation=='stop':
        atomic(control,{'stop':True});return
    lock=(root/'service.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    state=json.loads(status.read_text()) if status.exists() else {'jobs':{}}
    state.update(pid=os.getpid(),started_at=time.time(),phase='starting')
    stopping=False;child=None
    def stop(*_):
        nonlocal stopping
        stopping=True
        if child is not None and child.poll() is None:child.send_signal(signal.SIGTERM)
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    atomic(control,{'stop':False})
    for job in cfg['jobs']:
        if stopping or json.loads(control.read_text()).get('stop'):break
        name=job['name'];previous=state['jobs'].get(name,{})
        if previous.get('exit_code')==0:continue
        # Failed jobs are never blindly retried. A resume must be explicitly
        # requested by including its name in this configuration's retry list.
        if 'exit_code' in previous and name not in cfg.get('retry',[]):continue
        args=list(job['argv'])
        if Path(str(job['out'])+'.proof-reducer/checkpoint.json').exists() and '--resume' not in args:
            args.append('--resume')
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=cfg['source'],
                 TMPDIR=str(root/'tmp'),PROOF_REDUCER_HEAVY_LOCK=cfg['heavy_lock'])
        begun=time.time();log=root/'logs'/f'{name}-{int(begun)}.log'
        state.update(phase='running',active=name,updated_at=begun)
        state['jobs'][name]={'started_at':begun,'argv':args,'log':str(log),'out':job['out']}
        atomic(status,state)
        with log.open('wb') as stream:
            child=subprocess.Popen(args,cwd=root,env=env,stdout=stream,stderr=subprocess.STDOUT)
            while child.poll() is None:
                # Service control is a disk-backed stop request, not job polling
                # by an agent. The command itself enforces time/RSS/disk limits.
                if not stopping and json.loads(control.read_text()).get('stop'):stop()
                time.sleep(2)
            stream.flush();os.fsync(stream.fileno())
        state['jobs'][name].update(exit_code=child.returncode,wall_seconds=time.time()-begun,finished_at=time.time())
        state.update(updated_at=time.time(),active=None)
        atomic(status,state)
    state.update(phase='stopped' if stopping else 'complete',active=None,updated_at=time.time())
    atomic(status,state)
    lock.close()

if __name__=='__main__':main()
