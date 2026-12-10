"""Import-only archive cuts. Classification never elaborates project source.

Direct A/B classification is distinct from an import-closed executable cut:
a retained, non-aggregator outside module can still protect a class-A dependency.
Only surviving pure aggregators may have their import lines edited.
"""
import argparse
from collections import defaultdict, deque
import fcntl
import heapq
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import time

from .archive import connect
from .archive_kernel import ArchiveRunner
from .leanlean_tokens import remove_lean_comments
from .runtime import atomic, sha
from .volume_guard import active

IMPORT = re.compile(r'^\s*(?:(?:public|private|meta)\s+)*import\s+([\w\'.]+(?:\s+[\w\'.]+)*)\s*$')
MODIFIERS = r'(?:(?:local|scoped|private|protected|noncomputable|unsafe|public)\s+)*'
FLAGS = {
    'instance': re.compile(r'(?m)^\s*(?:@\[[^\]]*\]\s*)*'+MODIFIERS+r'instance\b|\battribute\s*\[[^\]]*\binstance\b'),
    'syntax_macro_notation': re.compile(r'(?m)^\s*'+MODIFIERS+r'(?:syntax|macro(?:_rules)?|elab(?:_rules)?|notation|infix[lr]?|prefix|postfix|declare_syntax_cat)\b'),
    'attribute': re.compile(r'@\[|(?m:^\s*'+MODIFIERS+r'(?:attribute|register_builtin_option|register_option)\b)'),
    'simp_set': re.compile(r'(?:@\[|\battribute\s*\[)[^\]]*\bsimp\w*\b|\b(?:register_simp_attr|register_simp_attribute)\b'),
    'initialize': re.compile(r'(?m)^\s*'+MODIFIERS+r'(?:builtin_)?initialize\b'),
}


def source_info(source, records):
    text=source.decode('utf-8');clean=remove_lean_comments(text)
    masked=remove_lean_comments(text,mask_strings=True)
    flags=[name for name,pattern in FLAGS.items() if pattern.search(masked)]
    imports=[];pure=records==0
    for line in clean.splitlines():
        if not line.strip():continue
        match=IMPORT.fullmatch(line)
        if match:imports.extend(match[1].split())
        else:pure=False
    return dict(pure_aggregator=pure,explicit_imports=imports,flags=flags)


def classify(graph, cone, pure):
    roots=set(graph);outside=roots-set(cone);users=defaultdict(set)
    for module,deps in graph.items():
        for dep in deps:
            if dep in roots:users[dep].add(module)
    # Pure aggregators are explicitly permitted by A, even if a caller provides
    # an import-based cone containing them. Owner cones have no such modules.
    source_cone=set(cone)-set(pure)
    b={m for m in outside if users[m] & source_cone}
    return outside-b,b,users


def executable_a(graph, a, pure):
    selected=set(a);protected={};queue=deque(set(graph)-selected-set(pure))
    while queue:
        user=queue.popleft()
        for dep in graph[user]:
            if dep not in selected:continue
            selected.remove(dep);protected[dep]=user
            if dep not in pure:queue.append(dep)
    edited={m for m in graph if m not in selected and set(graph[m])&selected}
    if edited-set(pure):raise ValueError('cut would edit a non-aggregator')
    return selected,protected,edited


def affected(users, seeds, removed=()):
    seen=set();pending=list(seeds)
    while pending:
        module=pending.pop()
        if module in seen:continue
        seen.add(module);pending.extend(users.get(module,()))
    return seen-set(removed)


def topological(graph):
    roots=set(graph);degree={m:len(set(d)&roots) for m,d in graph.items()};users=defaultdict(list)
    for m,deps in graph.items():
        for d in set(deps)&roots:users[d].append(m)
    queue=[m for m,n in degree.items()if n==0];heapq.heapify(queue);order=[]
    while queue:
        m=heapq.heappop(queue);order.append(m)
        for user in users[m]:
            degree[user]-=1
            if degree[user]==0:heapq.heappush(queue,user)
    if len(order)!=len(graph):raise ValueError('compiled root import graph has a cycle')
    return order


def fanouts(graph, cone, wanted, checkpoint=lambda *_:None):
    """Exact ancestor cardinalities with a live-frontier integer-bitset DP."""
    order=list(reversed(topological(graph)));ids={m:i for i,m in enumerate(order)}
    mask=0
    for m in cone:mask|=1<<ids[m]
    frontier={};result={};roots=set(graph)
    for i,m in enumerate(order):
        bits=frontier.pop(m,0)
        if m in wanted:result[m]=(bits.bit_count(),(bits&mask).bit_count())
        bits|=1<<ids[m]
        for dep in set(graph[m])&roots:frontier[dep]=frontier.get(dep,0)|bits
        if i%256==0:checkpoint(i,len(frontier))
    checkpoint(len(order),len(frontier))
    return result


def retained_frontiers(graph, removed):
    """Bypass deleted import bridges while retaining their surviving imports."""
    removed=set(removed);memo={};visiting=set()
    def expand(m):
        if m not in removed:return [m]
        if m in memo:return memo[m]
        if m in visiting:raise ValueError('cycle in removed import frontier')
        visiting.add(m);items=[];seen=set()
        for dep in graph[m]:
            for kept in expand(dep):
                if kept not in seen:seen.add(kept);items.append(kept)
        visiting.remove(m);memo[m]=items;return items
    for m in removed:expand(m)
    return memo


def cut_graph(graph, removed, pure):
    removed=set(removed);frontiers=retained_frontiers(graph,removed);result={};edited=set()
    for m,deps in graph.items():
        if m in removed:continue
        if set(deps)&removed:
            if m not in pure:raise ValueError('cut would edit a non-aggregator')
            edited.add(m)
        result[m]=list(dict.fromkeys(d for dep in deps for d in frontiers.get(dep,[dep])))
    # Every old retained dependency remains reachable after bypassing removed
    # bridges. Checking Main explicitly also catches an accidentally empty hub.
    def reach(g):
        seen=set();pending=['Main']if 'Main'in g else list(g)
        while pending:
            m=pending.pop()
            if m in seen or m not in g:continue
            seen.add(m);pending.extend(g[m])
        return seen
    if reach(result)!=reach(graph)-removed:raise ValueError('cut loses an unplanned surviving module')
    topological(result)
    return result,edited,frontiers


def import_edits(source, removed, replacements=None):
    """Edit physical import lines only; UTF-8 comments cannot shift byte spans."""
    raw=source.splitlines(keepends=True)
    clean=remove_lean_comments(source.decode('utf-8')).splitlines(keepends=True)
    if len(raw)!=len(clean):raise ValueError('source/comment line coverage differs')
    edits=[];offset=0;introduced=set()
    for line_number,(line,masked) in enumerate(zip(raw,clean,strict=True),1):
        if masked.strip():
            match=IMPORT.fullmatch(masked)
            if not match:raise ValueError('attempted import edit outside a pure aggregator')
            names=match[1].split();drop=[n for n in names if n in removed]
            if drop:
                kept=[]
                for n in names:
                    if n not in removed:kept.append(n);introduced.add(n);continue
                    for dep in (replacements or {}).get(n,[]):
                        if dep=='Init'or dep in introduced:continue
                        kept.append(dep);introduced.add(dep)
                # The whole physical line is an import command. Comments on
                # other lines and every non-import byte remain unchanged.
                ending=b'\r\n' if line.endswith(b'\r\n') else b'\n' if line.endswith(b'\n') else b''
                prefix=masked[:match.start(1)]
                after=b''.join((prefix+n).encode('utf-8')+(ending or b'\n')for n in kept) if kept else b''
                edits.append(dict(start=offset,end=offset+len(line),line=line_number,
                                  before=line.decode('utf-8'),after=after.decode('utf-8'),removed=drop))
            else:introduced.update(names)
        offset+=len(line)
    result=source
    for e in reversed(edits):result=result[:e['start']]+e['after'].encode('utf-8')+result[e['end']:]
    return result,edits


def totals(modules, metrics):
    return {key:sum(metrics[m][key] for m in modules) for key in ['modules','lines','tokens','physical_lines','bytes']}


def run(args):
    guard=active()
    if guard is None:raise ValueError('guarded external volume required')
    out=args.out.absolute();guard.check(out,need=2_000_000_000)
    for baseline in [args.project.resolve(),args.baseline_run.resolve()]:
        if out==baseline or baseline in out.parents or out in baseline.parents:raise ValueError('classification output overlaps a retained input')
    lock=(Path(os.environ['STAGE1_EXTERNAL_VOLUME'])/'stage2-runs/fold-s2-1205/heavy.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out.mkdir(parents=True,exist_ok=True);runner=ArchiveRunner(out,args.seconds)
    signal.signal(signal.SIGTERM,runner.stop);signal.signal(signal.SIGINT,runner.stop)
    measurement=args.baseline_run/'checkpoints/measurement';owner=args.baseline_run/'checkpoints/proof-cone/module-cone.json'
    identity=dict(project=str(args.project.resolve()),imports_sha256=sha(measurement/'imports.sqlite3'),
                  metrics_sha256=sha(measurement/'source-metrics.sqlite3'),owner_sha256=sha(owner),
                  classifier_sha256=sha(Path(__file__)))
    ident=out/'identity.json'
    if ident.exists() and json.loads(ident.read_text())!=identity:raise ValueError('classification checkpoint identity changed')
    atomic(ident,identity)
    db=sqlite3.connect('file:'+str(measurement/'imports.sqlite3')+'?mode=ro',uri=True)
    graph={m:json.loads(deps) for m,deps in db.execute("SELECT name,imports FROM modules WHERE package='root'")}
    records=dict(db.execute("SELECT name,records FROM modules WHERE package='root'"));db.close()
    summary=json.loads(owner.read_text())
    # Read the explicit module list, never infer an owner set from an import cone.
    cone=set(summary['used_root_modules']);roots=set(graph)
    if not cone<=roots:raise ValueError('owner set is outside the root inventory')
    db=sqlite3.connect('file:'+str(measurement/'source-metrics.sqlite3')+'?mode=ro',uri=True)
    metrics={m:dict(modules=1,lines=l,tokens=t,bytes=b,physical_lines=p)for m,l,t,b,p in db.execute('SELECT module,lines,tokens,bytes,physical_lines FROM metrics')};db.close()
    reference=sqlite3.connect('file:'+str(args.baseline_run/'checkpoints/native-copy/copy.sqlite3')+'?mode=ro',uri=True)
    data=connect(out/'classification.sqlite3');data.execute('CREATE TABLE IF NOT EXISTS source(module TEXT PRIMARY KEY, sha TEXT, pure INTEGER, flags TEXT)')
    began=time.monotonic();outside=roots-cone;pure=set();flags={}
    for i,m in enumerate(sorted(outside)):
        runner.check(out);rel='src/'+m.replace('.','/')+'.lean';source=args.project/rel
        expected=reference.execute('SELECT size,sha,mtime FROM files WHERE path=?',(rel,)).fetchone()
        old=data.execute('SELECT sha,pure,flags FROM source WHERE module=?',(m,)).fetchone()
        if not expected:raise ValueError('missing source receipt: '+m)
        stat=source.stat()
        if (stat.st_size,stat.st_mtime_ns)!=(expected[0],expected[2]):raise ValueError('immutable source version changed: '+m)
        if old:
            if old[0]!=expected[1]:raise ValueError('checkpoint source identity changed: '+m)
            info=dict(pure_aggregator=bool(old[1]),flags=json.loads(old[2]))
        else:
            raw=source.read_bytes()
            import hashlib
            digest=hashlib.sha256(raw).hexdigest()
            if digest!=expected[1]:raise ValueError('immutable source changed: '+m)
            info=source_info(raw,records[m])
            if info['pure_aggregator'] and (set(info['explicit_imports'])&roots)!=(set(graph[m])&roots):
                raise ValueError('pure aggregator source/compiled imports differ: '+m)
            data.execute('INSERT INTO source VALUES (?,?,?,?)',(m,digest,int(info['pure_aggregator']),json.dumps(info['flags'])))
        if info['pure_aggregator']:pure.add(m)
        flags[m]=info['flags']
        if i%128==0:
            data.commit();atomic(out/'progress.json',dict(phase='source flags',processed=i+1,total=len(outside)))
    data.commit();reference.close()
    a,b,users=classify(graph,cone,pure);selected,protected,edited=executable_a(graph,a,pure)
    _,verified_edited,frontiers=cut_graph(graph,selected,pure)
    if verified_edited!=edited:raise ValueError('aggregator edit set differs')
    rebuild=affected(users,edited,selected)
    atomic(out/'a-plan.json',dict(removed_modules=sorted(selected),retained_a_by_nonaggregator=protected,
        edited_aggregators=sorted(edited),rebuild_modules=sorted(rebuild),incone_rebuild_modules=sorted(rebuild&cone),
        source_edit_policy='only pure aggregator import lines; no declarations/statements edited'))
    source_edits={}
    for m in sorted(edited):
        raw=(args.project/'src'/Path(*m.split('.'))).with_suffix('.lean').read_bytes()
        after,edits=import_edits(raw,selected,frontiers)
        import hashlib
        source_edits[m]=dict(before_sha256=hashlib.sha256(raw).hexdigest(),after_sha256=hashlib.sha256(after).hexdigest(),edits=edits)
    atomic(out/'aggregator-edits.json',source_edits)
    def progress(i,live):
        runner.check(out);atomic(out/'progress.json',dict(phase='fanout',processed=i,total=len(graph),live_frontier=live))
    counts=fanouts(graph,cone,b,progress)
    data.execute('CREATE TABLE IF NOT EXISTS classified(module TEXT PRIMARY KEY, class TEXT, direct_incone TEXT, flags TEXT, fanout_root INTEGER, fanout_incone INTEGER)')
    for m in sorted(outside):
        total,inc=counts.get(m,(None,None))
        data.execute('INSERT OR REPLACE INTO classified VALUES (?,?,?,?,?,?)',(m,'A'if m in a else'B',json.dumps(sorted(users[m]&cone)),json.dumps(flags[m]),total,inc))
    data.commit();data.close()
    rate=96*3600/17276
    rank=[dict(module=m,root_fanout=counts[m][0],incone_fanout=counts[m][1],
               rebuild_seconds_estimate=counts[m][0]*rate,flags=flags[m])for m in sorted(b,key=lambda m:(counts[m][0],m))]
    atomic(out/'b-fanout-ranked.json',rank)
    result=dict(complete=True,whole=totals(graph,metrics),owner_cone=totals(cone,metrics),outside=totals(outside,metrics),
        classes={'A':totals(a,metrics),'B':totals(b,metrics)},pure_aggregators=len(pure),
        executable_a=totals(selected,metrics),held_a=totals(set(protected),metrics),edited_aggregators=len(edited),
        a_rebuild_root=len(rebuild),a_rebuild_incone=len(rebuild&cone),a_rebuild_seconds_estimate=len(rebuild)*rate,
        rebuild_seconds_per_module=rate,rebuild_rate_basis='User supplied earlier 17,276-module / 96 sequential hour sample; estimate, not a new candidate measurement.',
        flags={name:{'modules':sum(name in flags[m]for m in outside),'examples':[m for m in sorted(outside)if name in flags[m]][:10]}for name in FLAGS},
        flags_by_class={label:{name:sum(name in flags[m]for m in group)for name in FLAGS}for label,group in [('A',a),('B',b)]},
        examples={label:sorted(group)[:10]for label,group in [('A',a),('B',b),('executable_A',selected),('held_A',set(protected))]},
        classification_wall_seconds=time.monotonic()-began,accepted_savings=0,gate_passed=False)
    atomic(out/'classification.json',result);atomic(out/'progress.json',dict(complete=True,phase='complete'))
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['project','baseline-run','out']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--seconds',type=int,default=1800)
    print(json.dumps(run(p.parse_args(argv))),flush=True)


if __name__=='__main__':main()
