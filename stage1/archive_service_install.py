"""Install an explicitly configured archive launchd user agent, with frozen code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys

def digest(path):
    with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

def freeze_runtime(source,runtime):
    if runtime.exists():
        identity=json.loads((runtime/'identity.json').read_text())
        for rel,expected in identity['files'].items():
            if digest(runtime/rel)!=expected:raise ValueError('frozen runtime changed: '+rel)
        return identity
    runtime.mkdir();files={}
    for package in ('stage1','stage2'):
        for path in sorted((source/package).iterdir()):
            if path.is_file()and path.suffix in ('.py','.lean','.sh'):
                rel=path.relative_to(source);out=runtime/rel;out.parent.mkdir(exist_ok=True);shutil.copyfile(path,out)
                if digest(path)!=digest(out):raise ValueError('frozen runtime copy mismatch')
                files[str(rel)]=digest(out)
    identity=dict(files=files,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip(),runtime_policy='immutable per-file SHA256')
    (runtime/'identity.json').write_text(json.dumps(identity,indent=2)+'\n');return identity

def install(source,config,home=None,load=False,epoch='v1',replace_config=False):
    home=home or Path.home();cfg=json.loads(config.read_text());root=Path(cfg['root']);runtime=Path(cfg['runtime'])
    os.environ.update(cfg['environment'])
    from .volume_guard import active
    guard=active()
    if guard is None:raise ValueError('external volume required')
    guard.check(root,need=256*1024**2)
    if shutil.disk_usage(home).free<=26_000_000_000:raise ValueError('internal floor plus shutdown reserve refuses install')
    freeze_runtime(source,runtime)
    internal=home/('Library/Application Support/ProofReducer/rh-archive-1210'+(''if epoch=='v1'else'-'+epoch));internal.mkdir(parents=True,exist_ok=True)
    bootstrap=internal/'bootstrap.py';shutil.copyfile(runtime/'stage1/archive_service_bootstrap.py',bootstrap)
    local_config=internal/'config.json';shutil.copyfile(config,local_config)
    command=internal/'rh-service'
    # argv is forwarded as distinct shell words; no user-controlled expansion.
    import shlex
    command.write_text('#!/bin/sh\nexport PYTHONDONTWRITEBYTECODE=1\nexport PYTHONPATH='+shlex.quote(str(runtime))+'\nexec '+shlex.quote(sys.executable)+' -B -m stage1.archive_service "$@" --config '+shlex.quote(str(local_config))+'\n');command.chmod(0o755)
    label='org.proofreducer.rharchive';agents=home/'Library/LaunchAgents';agents.mkdir(exist_ok=True)
    plist=agents/(label+'.plist')
    if plist.exists():
        if not replace_config:raise ValueError('launchd configuration already exists; inspect before replacing')
        previous=plistlib.loads(plist.read_bytes())
        if previous.get('Label')!=label or not any('/Application Support/ProofReducer/'in str(x)for x in previous.get('ProgramArguments',[])):raise ValueError('refuse to replace an unknown launchd agent')
        loaded=subprocess.run(['/bin/launchctl','print','gui/'+str(os.getuid())+'/'+label],capture_output=True)
        if loaded.returncode==0:raise ValueError('drain and boot out the prior agent before replacing its configuration')
        (internal/'previous-launchd.plist').write_bytes(plist.read_bytes())
    data=dict(Label=label,ProgramArguments=['/usr/sbin/taskpolicy','-d','default','-g','default',sys.executable,'-B',str(bootstrap),'--config',str(local_config)],WorkingDirectory=str(internal),RunAtLoad=True,KeepAlive=True,StartOnMount=True,ThrottleInterval=60,ExitTimeOut=120,ProcessType='Standard',LowPriorityIO=False,LowPriorityBackgroundIO=False,StandardOutPath='/dev/null',StandardErrorPath='/dev/null',EnvironmentVariables=dict(PYTHONDONTWRITEBYTECODE='1'))
    plist.write_bytes(plistlib.dumps(data))
    receipt=dict(label=label,epoch=epoch,plist=str(plist),plist_sha256=digest(plist),bootstrap_sha256=digest(bootstrap),config_sha256=digest(local_config),runtime_identity_sha256=digest(runtime/'identity.json'),status_command=str(command)+' status',stop_command=str(command)+' stop all',internal_files=[str(x)for x in (bootstrap,local_config,command,plist)],internal_free=shutil.disk_usage(home).free,external_free=shutil.disk_usage(root).free)
    (root/('installation.json'if epoch=='v1'else'installation-'+epoch+'.json')).write_text(json.dumps(receipt,indent=2)+'\n')
    if load:subprocess.run(['/bin/launchctl','bootstrap','gui/'+str(os.getuid()),str(plist)],check=True)
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--load',action='store_true');p.add_argument('--epoch',default='v1');p.add_argument('--replace-config',action='store_true');a=p.parse_args()
    if not a.epoch.replace('-','').isalnum():p.error('invalid epoch')
    print(json.dumps(install(a.source,a.config,load=a.load,epoch=a.epoch,replace_config=a.replace_config)),flush=True)

if __name__=='__main__':main()
