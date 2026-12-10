"""Whole class-A import components; no Lean elaboration."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sqlite3
import time
from .archive_cut import load_graph
from .archive_modules import affected, classify, executable_a, totals
from .archive_kernel import ArchiveRunner
from .runtime import atomic, sha
from .volume_guard import active


def components(graph, a, pure):
    a,pure=set(a),set(pure);nonpure=a-pure;parent={m:m for m in a}
    selected,protected,_=executable_a(graph,a,pure)
    def find(m):
        while parent[m]!=m:parent[m]=parent[parent[m]];m=parent[m]
        return m
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    users=defaultdict(set)
    for user,deps in graph.items():
        for dep in deps:
            if dep in graph:users[dep].add(user)
            if user in nonpure and dep in a and (user in selected)==(dep in selected):union(user,dep)
    groups=defaultdict(set)
    for m in a:groups[find(m)].add(m)
    result=[]
    for group in sorted(groups.values(),key=lambda g:min(g)):
        blockers=sorted({u for m in group for u in users[m] if u not in group and u not in pure})
        edited={u for m in group for u in users[m] if u not in group}
        eligible=group<=selected
        if eligible and (blockers or not edited<=pure):raise ValueError('component importer rule violated')
        result.append(dict(id=min(group),members=sorted(group),blockers=blockers,eligible=eligible,
                           edited_aggregators=sorted(edited)if eligible else [],
                           retention_witness={m:protected[m]for m in group if m in protected}))
    safe=set().union(*(set(c['members'])for c in result if c['eligible']))
    fixed,_,_=executable_a(graph,a,pure)
    if safe!=fixed:raise ValueError('component union disagrees with greatest deletion fixpoint')
    return result,users


def referenced_components(removed, authored, ilean, groups):
    """Conservative restores from surviving source uses after a build failure.

    This is source compatibility evidence, not proof that each restore is
    individually necessary. Generated copies without source anchors are left
    to the unchanged compiler/kernel gate.
    """
    removed=set(removed);owners={m:c['id']for c in groups for m in c['members']};restore=set();evidence=[]
    for module,data in ilean.items():
        if data.get('version')!=5 or data.get('module')!=module:raise ValueError('source reference identity differs')
        for encoded,locations in data.get('references',{}).items():
            target=json.loads(encoded).get('c')
            if not isinstance(target,dict):continue
            owner,name=target.get('m'),target.get('n')
            if owner not in removed or name not in authored.get(owner,set())or not locations.get('usages'):continue
            component=owners[owner];restore.add(component)
            for use in locations['usages']:
                evidence.append(dict(component=component,removed_module=owner,name=name,referring_module=module,line=use[0]+1,start_character=use[1],end_line=use[2]+1,end_character=use[3],source_command=use[4]if len(use)>4 else None,basis='surviving source reference; individual necessity not separately tested'))
    return restore,evidence


def run(args):
    guard=active()
    if guard is None:raise ValueError('external volume required')
    guard.check(args.out,need=128*1024**2)
    for source in [args.baseline_run.resolve(),args.classification.resolve()]:
        if args.out.resolve()==source or source in args.out.resolve().parents or args.out.resolve()in source.parents:
            raise ValueError('component evidence overlaps retained inputs')
    args.out.mkdir(exist_ok=True,parents=True)
    runner=ArchiveRunner(args.out,args.seconds);runner.rss_limit_kib=30*1024**2
    began=time.monotonic();graph=load_graph(args.baseline_run)
    owner=args.baseline_run/'checkpoints/proof-cone/module-cone.json'
    cone=set(json.loads(owner.read_text())['used_root_modules'])
    db=sqlite3.connect('file:'+str(args.classification/'classification.sqlite3')+'?mode=ro',uri=True)
    pure={m for m,p in db.execute('SELECT module,pure FROM source')if p};db.close()
    a,b,_=classify(graph,cone,pure);groups,users=components(graph,a,pure)
    db=sqlite3.connect('file:'+str(args.baseline_run/'checkpoints/measurement/source-metrics.sqlite3')+'?mode=ro',uri=True)
    metrics={m:dict(modules=1,lines=l,tokens=t,bytes=z,physical_lines=p)for m,l,t,z,p in db.execute('SELECT module,lines,tokens,bytes,physical_lines FROM metrics')};db.close()
    for i,c in enumerate(groups):
        if i%64==0:runner.check(args.out)
        c['payload']=totals(c['members'],metrics)
        if c['eligible']:
            rebuild=affected(users,c['edited_aggregators'],c['members'])
            c['rebuild_modules']=sorted(rebuild);c['rebuild_root']=len(rebuild);c['rebuild_incone']=len(rebuild&cone)
    selected=set().union(*(set(c['members'])for c in groups if c['eligible']))
    edited={u for m in selected for u in users[m]if u not in selected}
    rebuild=affected(users,edited,selected)
    cohort=dict(removed_modules=sorted(selected),rebuild_modules=sorted(rebuild),projected_removal=totals(selected,metrics),source='whole connected class-A components')
    atomic(args.out/'largest-cohort.json',cohort)
    atomic(args.out/'components.json',groups)
    atomic(args.out/'components-summary.json',dict(class_a=totals(a,metrics),components=len(groups),
        eligible_components=sum(c['eligible']for c in groups),blocked_components=sum(not c['eligible']for c in groups),
        eligible=totals(selected,metrics),blocked=totals(a-selected,metrics),
        previous_fixpoint_modules=len(json.loads((args.classification/'a-plan.json').read_text())['removed_modules']),
        new_modules_beyond_previous_fixpoint=0,edited_aggregators=sorted(edited),rebuild_root=len(rebuild),rebuild_incone=len(rebuild&cone),
        owner_sha256=sha(owner),classification_sha256=sha(args.classification/'classification.json'),
        wall_seconds=time.monotonic()-began,accepted_savings=0,tier='projected'))
    return json.loads((args.out/'components-summary.json').read_text())


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['baseline-run','classification','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--seconds',type=int,default=1200)
    print(json.dumps(run(p.parse_args(argv))),flush=True)


if __name__=='__main__':main()
