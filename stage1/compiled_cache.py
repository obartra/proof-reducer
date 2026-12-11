"""Reuse a native inventory only for byte-identical source and compiled context.

This caches analysis, never a build or kernel/axiom/statement gate. Unknown or
symlinked artifact contexts fall back to the native reader.
"""
import gzip
import json
import os
from pathlib import Path

from .runtime import atomic,manifest,sha


def context(root,runner):
    root=Path(root)
    if (root/'.lake').is_symlink():raise ValueError('symlinked Lake context')
    source=manifest(root)
    for name in ('report.md','report.json'):source.pop(name,None)
    artifacts={}
    for folder,dirs,files in os.walk(root/'.lake',followlinks=False):
        base=Path(folder);dirs[:]=[d for d in dirs if d!='.git']
        if any((base/d).is_symlink() for d in dirs):raise ValueError('symlinked compiled context')
        for name in sorted(files):
            if not name.endswith(('.olean','.ilean','.olean.private','.olean.server')):continue
            p=base/name
            if p.is_symlink():raise ValueError('symlinked compiled artifact')
            artifacts[p.relative_to(root).as_posix()]=sha(p)
            if len(artifacts)%256==0:runner.check(root)
    if not artifacts:raise ValueError('missing compiled context')
    from .adapter import HELPER
    return dict(source=source,artifacts=artifacts,native_helper_sha256=sha(HELPER))


def save(root,index,out,runner):
    out=Path(out)
    runner.admit('export-compiled-inventory-cache',out,
                 32*1024**2+sum(len(row['declarations']) for row in index)*2048,
                 basis='content-bound native inventory and context hashes')
    try:binding=context(root,runner)
    except (OSError,ValueError) as exc:
        atomic(out/'compiled-inventory-cache.json',dict(available=False,reason=str(exc)))
        return
    path=out/'compiled-inventory.json.gz'
    with gzip.open(path,'wt') as f:json.dump(index,f,sort_keys=True)
    atomic(out/'compiled-inventory-cache.json',dict(available=True,context=binding,
        inventory_sha256=sha(path),gate_sha256=sha(out/'gate.json'),
        policy='Native inventory only; source build and all final gates still run'))


def load(root,after,final,runner):
    final=Path(final);path=final/'compiled-inventory-cache.json'
    if not path.is_file():return None
    binding=json.loads(path.read_text())
    if not binding.get('available'):return None
    inventory=final/'compiled-inventory.json.gz'
    if sha(inventory)!=binding['inventory_sha256'] or sha(final/'gate.json')!=binding['gate_sha256']:
        raise ValueError('native inventory cache evidence changed')
    try:
        if context(after,runner)!=binding['context'] or context(root,runner)!=binding['context']:
            return None
    except (OSError,ValueError):return None
    with gzip.open(inventory,'rt') as f:return json.load(f)
