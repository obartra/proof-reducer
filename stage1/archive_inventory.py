"""Frozen source anchors and compiled provenance for archive module cuts."""
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from .archive_cut import configure,require_pin
from .archive_cone import scheduled_source
from .generated_inventory import dependency_sources,named_family
from .runtime import atomic,sha
from .stream import key


def typed_source_anchors(artifacts):
    # .ilean names are strings, but Lean's private discriminator is Name.num.
    # Keep both interpretations conservatively: an authored private eq_1 must
    # never be mistaken for an automatically generated copy of a public parent.
    anchors=set()
    for spec in artifacts:
        prefix=['_private',*spec['module'].split('.')]
        for name in spec['source_names']:
            parts=name.split('.');anchors.add(tuple(parts))
            at=len(prefix)
            if parts[:at]==prefix and len(parts)>at and parts[at].isdigit():
                parts[at]=int(parts[at]);anchors.add(tuple(parts))
    return anchors


def prepare(project,evidence,plan,runner):
    path=evidence/'inventory-plan.json'
    selected=sorted(set(plan['rebuild_modules'])|set(plan['removed_modules']))
    artifacts=[]
    for i,m in enumerate(selected):
        if i%16==0:runner.check(evidence)
        stem=Path(*m.split('.'));artifacts.append(dict(module=m,source=str((project/'src'/stem).with_suffix('.lean')),ilean=str((project/'.lake/build/lib/lean'/stem).with_suffix('.ilean')),olean=str((project/'.lake/build/lib/lean'/stem).with_suffix('.olean'))))
    bound,_=dependency_sources(artifacts);anchors=typed_source_anchors(bound)
    result=dict(source_anchors=[list(k)for k in sorted(anchors,key=repr)],artifacts=bound,plan_sha256=sha(evidence/'plan.json'),policy='source and unknown exact; compiler-generated helpers audited')
    if path.exists()and json.loads(path.read_text())!=result:raise ValueError('prebuild inventory anchors changed')
    atomic(path,result);return result


def read_records(workspace,selected,reader,toolchain,evidence,runner,label):
    configure(workspace,toolchain);require_pin(workspace,toolchain,runner);prefix=evidence/(str(time.time_ns())+'-'+label)
    request=prefix.with_suffix('.request.json');output=prefix.with_suffix('.jsonl');atomic(request,dict(modules=selected,indexed=[]))
    receipt=runner.run('read-'+label+'-compiled-inventory',[str(reader),'stream',str(request),str(output)],workspace)
    current=None;rows={};headers={};complete=[]
    for line in output.read_text().splitlines():
        row=json.loads(line)
        if 'module'in row:
            current=row['module']
            if current not in selected or current in rows:raise ValueError('unexpected inventory module')
            rows[current]=[];headers[current]=row
        elif 'complete'in row:
            if row['complete']!=current or len(rows[current])!=headers[current]['count']:raise ValueError('incomplete module inventory')
            complete.append(current);current=None
        else:
            if current is None:raise ValueError('inventory record without module')
            rows[current].append(row)
    if current is not None or set(complete)!=set(selected):raise ValueError('missing compiled inventory')
    return rows,headers,dict(receipt=receipt,output=str(output),output_sha256=sha(output))


def diff_records(before,after,anchors):
    generated=[];bad={}
    for m in after:
        old={tuple(r['key']):r for r in before[m]};new={tuple(r['key']):r for r in after[m]}
        for k in old.keys()|new.keys():
            x,y=old.get(k),new.get(k)
            if x==y:continue
            info=named_family(k,anchors)
            if info is not None:generated.append(dict(module=m,**info,before=x,after=y,kind='appearance'if x is None else'disappearance'if y is None else'change'))
            elif x is None or y is None or(x['kind'],x['typeHash'])!=(y['kind'],y['typeHash']):bad.setdefault(m,[]).append(dict(key=list(k),before=x,after=y))
    return generated,bad


def check(project,baseline,baseline_run,evidence,plan,toolchain,runner):
    frozen=json.loads((evidence/'inventory-plan.json').read_text())
    if frozen['plan_sha256']!=sha(evidence/'plan.json'):raise ValueError('inventory source plan changed')
    bound,_=dependency_sources(frozen['artifacts']);anchors=typed_source_anchors(bound)
    if {tuple(k)for k in frozen['source_anchors']}!=anchors:raise ValueError('frozen typed source anchors differ')
    if bound!=frozen['artifacts']:raise ValueError('frozen baseline source anchors changed')
    anchors={k:[None]for k in anchors}
    reader=baseline_run/'checkpoints/proof-cone/reader';identity=json.loads((reader/'identity.json').read_text());binary=reader/'Native'
    if identity['source_sha256']!=hashlib.sha256(scheduled_source().encode()).hexdigest()or identity['binary_sha256']!=sha(binary):raise ValueError('frozen reader identity differs')
    modules=plan['rebuild_modules'];old_modules=sorted(set(modules)|set(plan['removed_modules']))
    before,bh,br=read_records(baseline,old_modules,binary,toolchain,evidence,runner,'baseline')
    after,ah,ar=read_records(project,modules,binary,toolchain,evidence,runner,'candidate')
    generated,bad=diff_records(before,after,anchors)
    db=sqlite3.connect('file:'+str(baseline_run/'checkpoints/proof-cone/cone.sqlite3')+'?mode=ro',uri=True);graph={m:json.loads(x)for m,x in db.execute('SELECT name,imports FROM modules')};new_graph={m:x for m,x in graph.items()if m not in plan['removed_modules']}
    for m,row in ah.items():new_graph[m]=row['imports']
    def order(g):
        seen={};todo=[('Main',False)]
        while todo:
            m,end=todo.pop()
            if m in seen:continue
            if end:seen[m]=len(seen)
            else:todo.append((m,True));todo.extend((x,False)for x in reversed(g[m]))
        return seen
    old_order,new_order=order(graph),order(new_graph)
    stable=[m for m in old_order if m not in plan['removed_modules']]==list(new_order)
    if not stable:raise ValueError('retained import order changed; global owner audit required')
    removed=[];owner_events={}
    affected_keys={tuple(r['key'])for m in plan['removed_modules']for r in before[m]}|{tuple(e['key'])for e in generated}
    before_by_key={};after_by_key={}
    for m in modules:
        for r in before[m]:before_by_key.setdefault(tuple(r['key']),set()).add(m)
        for r in after[m]:after_by_key.setdefault(tuple(r['key']),set()).add(m)
    def owners(k):
        old={row[0]for row in db.execute('SELECT owner FROM declarations WHERE id=?',(key(k),))if row[0]in old_order}
        new=(old-set(plan['removed_modules'])-before_by_key.get(k,set()))|after_by_key.get(k,set())
        first=min(old,key=old_order.__getitem__)if old else None;last=min(new,key=new_order.__getitem__)if new else None
        if first!=last:owner_events[k]=dict(key=list(k),before=first,after=last,compiler_generated=named_family(k,anchors)is not None,kind='disappearance'if last is None else'appearance'if first is None else'owner_change')
        return first,last
    for k in affected_keys:owners(k)
    for m in plan['removed_modules']:
        for row in before[m]:
            k=tuple(row['key']);old,new=owners(k);removed.append(dict(module=m,**row,canonical_before=old,canonical_after=new,record_class='source'if k in anchors else'generated-helper'if named_family(k,anchors)is not None else'unknown',status='planned module removal'))
    db.close();result=dict(complete=not bad,passed=not bad,rebuilt_modules=modules,plan_sha256=sha(evidence/'plan.json'),inventory_plan_sha256=sha(evidence/'inventory-plan.json'),candidate_compiled_sha256={m:sha((project/'.lake/build/lib/lean'/Path(*m.split('.'))).with_suffix('.olean'))for m in modules},net_record_reduction=sum(len(before[m])for m in old_modules)-sum(len(after[m])for m in modules),removed_record_occurrences=len(removed),removed_records=removed,generated_changes=generated,canonical_changes=list(owner_events.values()),canonical_disappearances=sum(v['after']is None for v in owner_events.values()),canonical_owner_moves=sum(v['after']is not None for v in owner_events.values()),unplanned_source_changes=bad,retained_import_order_unchanged=stable,reader_identity=identity,receipts=dict(baseline=br,candidate=ar),full_gate_passed=False)
    atomic(evidence/'compiled-inventory-audit.json',result)
    if bad:raise ValueError('source/unknown compiled inventory differs from plan: '+str(sorted(bad)))
    return result
