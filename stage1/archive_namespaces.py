"""Conservative namespace-open retention supplement to .ilean constant closure."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time

from .archive_cut import load_graph
from .archive_source_refs import safe_cut
from .leanlean_tokens import remove_lean_comments
from .runtime import atomic, sha

NAME = r"[A-Za-z_][A-Za-z_0-9'.]*"


def open_names(raw):
    text=remove_lean_comments(raw.decode(),mask_strings=True)
    result=[]
    # Lean permits an indented continuation of an `open` list. A line-only
    # parser missed DZeroHecke in the aborted B run.
    for match in re.finditer(r'\bopen\s+([^\n]*(?:\n[ \t]+'+NAME+r'(?:[ \t]+'+NAME+r')*[ \t]*)*)',text):
        value=match[1].strip()
        if value.startswith('scoped '):continue
        for word in re.findall(NAME,value):
            if word in ('in','hiding','renaming'):break
            result.append(word)
    return sorted(set(result))


def declared_namespaces(raw):
    stack=[];result=set()
    for line in remove_lean_comments(raw.decode(),mask_strings=True).splitlines():
        m=re.match(r'\s*(namespace|section|end)\b\s*('+NAME+r')?',line)
        if not m:continue
        kind,name=m.groups()
        if kind=='end':
            if stack:stack.pop()
        elif kind=='section':stack.append(None)
        elif name:
            parent=next((x for x in reversed(stack)if x),None)
            full=(parent+'.'+name)if parent and not name.startswith(parent+'.')else name
            result.add(full);stack.append(full)
    return result


def reachable(module,graph,common):
    seen=set();todo=list(graph[module])
    while todo:
        m=todo.pop()
        if m in seen:continue
        if m=='Mathlib':seen.update(common);continue
        seen.add(m);todo.extend(graph.get(m,()))
    return seen


def retain_namespace_providers(removed, reachable_providers):
    """One surviving provider suffices; otherwise retain one deterministic owner."""
    providers=set(reachable_providers)
    if not providers or providers-set(removed):return None
    return min(providers)


def run(baseline,plan_path,references,out):
    from .volume_guard import active
    guard=active()
    if guard is None:raise ValueError('external volume required')
    guard.check(out,need=128*1024**2);out.mkdir(parents=True,exist_ok=True)
    began=time.monotonic();plan=json.loads(plan_path.read_text());initial=set(plan['removed_modules']);removed=set(initial)
    root=load_graph(baseline)
    db=sqlite3.connect('file:'+str(baseline/'checkpoints/measurement/imports.sqlite3')+'?mode=ro',uri=True)
    graph={m:json.loads(deps)for m,deps in db.execute('SELECT name,imports FROM modules')};db.close()
    common=reachable('Mathlib',graph,set())|{'Mathlib'}
    db=sqlite3.connect('file:'+str(baseline/'checkpoints/proof-cone/cone.sqlite3')+'?mode=ro',uri=True)
    removed_ns=defaultdict(set)
    for ident,owner in db.execute('SELECT id,owner FROM declarations'):
        if owner not in initial:continue
        parts=json.loads(ident)
        for n in range(1,len(parts)):
            if all(isinstance(p,str)for p in parts[:n]):removed_ns['.'.join(parts[:n])].add(owner)
    for owner in sorted(initial):
        p=baseline/'baseline-cache/src'/Path(*owner.split('.')).with_suffix('.lean')
        for ns in declared_namespaces(p.read_bytes()):removed_ns[ns].add(owner)
    suffixes=defaultdict(set)
    for ns in removed_ns:suffixes[ns.rsplit('.',1)[-1]].add(ns)
    providers={}
    def owners(ns):
        if ns not in providers:
            prefix=json.dumps(ns.split('.'),separators=(',',':'))[:-1]+','
            providers[ns]={m for m, in db.execute('SELECT DISTINCT owner FROM declarations WHERE id>=? AND id<?',(prefix,prefix+'\uffff'))}|removed_ns[ns]
        return providers[ns]
    ref=sqlite3.connect('file:'+str(references)+'?mode=ro',uri=True);edges=defaultdict(set)
    for u,v in ref.execute('SELECT consumer,owner FROM edges'):edges[u].add(v)
    ref.close()
    manifest=sqlite3.connect('file:'+str(baseline/'checkpoints/native-copy/copy.sqlite3')+'?mode=ro',uri=True)
    todo=list(plan['rebuild_modules']);seen=set();restores=[];checked={}
    while todo:
        module=todo.pop()
        if module in seen or module in removed:continue
        seen.add(module);path='src/'+module.replace('.','/')+'.lean';raw=(baseline/'baseline-cache'/path).read_bytes()
        digest=hashlib.sha256(raw).hexdigest();expected=manifest.execute('SELECT sha FROM files WHERE path=?',(path,)).fetchone()
        if not expected or expected[0]!=digest:raise ValueError('namespace source differs from pinned copy: '+module)
        words=open_names(raw);matches={ns for word in words for ns in suffixes.get(word.rsplit('.',1)[-1],())if ns==word or ns.endswith('.'+word)}
        checked[module]=dict(source_sha256=digest,open_names=words)
        closure=reachable(module,graph,common)if matches else set()
        for ns in sorted(matches):
            owner=retain_namespace_providers(removed,owners(ns)&closure)
            if owner is None:continue
            removed.remove(owner)
            before=set(removed);removed,reasons=safe_cut(root,removed,edges)
            newly=(before-removed)|{owner};todo.extend(newly)
            restores.append(dict(consumer=module,namespace=ns,retained_provider=owner,transitive_constant_restores=sorted(before-removed),source_sha256=digest))
        if len(seen)%32==0:
            guard.check(out);atomic(out/'status.json',dict(phase='namespace-retention',checked=len(seen),queued=len(todo),restored=len(initial-removed),wall_seconds=time.monotonic()-began))
    db.close();manifest.close()
    result=dict(plan_sha256=sha(plan_path),reference_graph_sha256=sha(references),removed_modules=sorted(removed),restored_modules=sorted(initial-removed),namespace_restores=restores,checked_source=checked,wall_seconds=time.monotonic()-began,policy='retain namespace providers used by surviving source opens, then transitive ilean constant closure; conservative suffix resolution; unchanged source bodies')
    atomic(out/'namespace-plan.json',result);atomic(out/'status.json',dict(phase='complete',checked=len(seen),restored=len(initial-removed),wall_seconds=result['wall_seconds']))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['baseline','plan','references','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();run(a.baseline,a.plan,a.references,a.out)

if __name__=='__main__':main()
