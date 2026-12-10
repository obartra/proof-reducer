"""Registration-preserving class-B import plans; no project elaboration."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import statistics
import time
import re

from .archive_cut import load_graph
from .archive_modules import retained_frontiers,affected,topological,source_info,import_edits,fanouts,totals,IMPORT
from .leanlean_tokens import remove_lean_comments
from .core import metrics
from .runtime import atomic,sha

REGISTRATION_WORDS=re.compile(r'\b(?:instance|syntax|macro|macro_rules|elab|elab_rules|notation|infixl|infixr|prefix|postfix|declare_syntax_cat|attribute|register_simp_attr|register_simp_attribute|initialize|builtin_initialize|deriving|class|scoped|run_cmd|run_elab|run_tac|export)\b')

def registration_flags(raw):
    clean=remove_lean_comments(raw.decode(),mask_strings=True)
    # Opening an already imported scope is not a declaration of new syntax or
    # registration. Actual `scoped` declarations remain protected below.
    clean=re.sub(r'\bopen\s+scoped\b',' ',clean)
    return sorted(set(REGISTRATION_WORDS.findall(clean)))

def registration_overlay(project,classification,out):
    db=sqlite3.connect('file:'+str(classification/'classification.sqlite3')+'?mode=ro',uri=True);rows=list(db.execute('SELECT module,sha,flags FROM source'));db.close();extra=[];began=time.monotonic()
    for i,(m,digest,flags)in enumerate(rows):
        raw=(project/'src'/Path(*m.split('.')).with_suffix('.lean')).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('registration overlay source differs: '+m)
        words=registration_flags(raw)
        if words and not json.loads(flags):extra.append(dict(module=m,flags=words,source_sha256=digest))
        if i%256==0:atomic(out/'registration-progress.json',dict(checked=i+1,total=len(rows)))
    result=dict(additional_retained=extra,source_modules_checked=len(rows),wall_seconds=time.monotonic()-began,policy='conservative keyword overlay, including deriving, class, scoped and command execution; comments and strings masked')
    atomic(out/'registration-overlay.json',result);return result

def overlay_flags(flags,overlay):
    for row in overlay.get('additional_retained',[]):flags.setdefault(row['module'],[]).extend('conservative_'+f for f in row['flags'])
    return flags

def header_edits(source,removed,replacements):
    """Use the existing exact import editor on the header, preserving the body."""
    lines=source.splitlines(keepends=True);clean=remove_lean_comments(source.decode()).splitlines(keepends=True)
    if len(lines)!=len(clean):raise ValueError('header comment line coverage differs')
    stop=0
    for i,line in enumerate(clean):
        if not line.strip()or IMPORT.fullmatch(line):stop=i+1
        else:break
    header=b''.join(lines[:stop]);after,edits=import_edits(header,removed,replacements)
    result=after+b''.join(lines[stop:])
    # Never rewrite a command containing a declaration/instance/attribute.
    if result[len(after):]!=source[len(header):]:raise ValueError('source body changed during header edit')
    return result,edits

def graph_cut(graph,removed):
    removed=set(removed)
    if not removed<=graph.keys():raise ValueError('removed module outside root graph')
    fronts=retained_frontiers(graph,removed);edited=set();new={}
    for m,deps in graph.items():
        if m in removed:continue
        if set(deps)&removed:edited.add(m)
        new[m]=list(dict.fromkeys(k for d in deps for k in fronts.get(d,[d])))
    topological(new)
    def reach(g):
        seen=set();todo=['Main']
        while todo:
            m=todo.pop()
            if m in seen or m not in g:continue
            seen.add(m);todo.extend(g[m])
        return seen
    if reach(new)!=reach(graph)-removed:raise ValueError('class-B cut loses an unplanned surviving module')
    return new,edited,fronts

def make_plan(project,baseline_run,classification,removed,metrics_by_module,overlay=None):
    graph=load_graph(baseline_run);removed=set(removed)
    db=sqlite3.connect('file:'+str(classification/'classification.sqlite3')+'?mode=ro',uri=True)
    rows={m:(digest,json.loads(flags))for m,digest,flags in db.execute('SELECT module,sha,flags FROM source')};db.close()
    if overlay:
        for row in overlay['additional_retained']:
            if rows[row['module']][0]!=row['source_sha256']:raise ValueError('registration overlay binding differs')
            rows[row['module']][1].extend(row['flags'])
    reference=sqlite3.connect('file:'+str(baseline_run/'checkpoints/native-copy/copy.sqlite3')+'?mode=ro',uri=True)
    if any(rows[m][1]for m in removed):raise ValueError('registration-bearing module cannot be removed')
    cone=set(json.loads((baseline_run/'checkpoints/proof-cone/module-cone.json').read_text())['used_root_modules'])
    if removed&cone:raise ValueError('class-B cut intersects frozen proof-owner cone')
    new,edited,fronts=graph_cut(graph,removed);users=defaultdict(set)
    for m,deps in graph.items():
        for d in deps:users[d].add(m)
    rebuild=affected(users,edited,removed);edits={};delta=dict(lines=0,tokens=0,bytes=0,physical_lines=0)
    for m in sorted(edited):
        path=project/'src'/Path(*m.split('.')).with_suffix('.lean');before=path.read_bytes()
        expected=reference.execute('SELECT sha FROM files WHERE path=?',('src/'+m.replace('.','/')+'.lean',)).fetchone()
        if expected is None or hashlib.sha256(before).hexdigest()!=expected[0]:raise ValueError('frozen class-B source differs: '+m)
        after,changes=header_edits(before,removed,fronts)
        if not changes:raise ValueError('compiled changed import absent from physical header: '+m)
        info=source_info(after,0)
        if set(info['explicit_imports'])|{'Init'}!=set(new[m])|{'Init'}:raise ValueError('class-B source header differs from planned compiled import frontier: '+m)
        edits[m]=dict(before_sha256=hashlib.sha256(before).hexdigest(),after_sha256=hashlib.sha256(after).hexdigest(),after_source=after.decode(),changes=changes)
        bm,am=metrics(before),metrics(after)
        delta['lines']+=am['lines']-bm['lines'];delta['tokens']+=am['leanlean_tokens']-bm['leanlean_tokens'];delta['bytes']+=len(after)-len(before);delta['physical_lines']+=len(after.splitlines())-len(before.splitlines())
    reference.close();payload=totals(removed,metrics_by_module);net=dict(payload)
    for k,v in delta.items():net[k]-=v
    return dict(removed_modules=sorted(removed),edited_aggregators=sorted(edited),edited_import_modules=sorted(edited),rebuild_modules=sorted(rebuild),topological_rebuild=[m for m in topological(new)if m in rebuild],edits=edits,rewritten_imports={m:new[m]for m in edited},projected_removal=payload,aggregator_delta=delta,projected_net_removal=net,registration_preservation='every flagged module retained; surviving import frontier preserved; source bodies byte-identical',source_edit_policy='import headers only, including non-aggregators; no retained source-command edits',classification_sha256=sha(classification/'classification.json'))

def cost_model(prior,contexts):
    built={m:v for m,v in json.loads((prior/'candidates/A005-source-restored/records/build-progress.json').read_text())['modules'].items()if contexts[m]<=79787}
    ratios=sorted(v['receipt']['wall_seconds']/max(1,contexts[m])for m,v in built.items())
    factor=ratios[min(len(ratios)-1,math.ceil(.9*len(ratios))-1)]
    return dict(source_context_seconds_p90=factor,source_samples=len(built),source_floor_seconds=20.,main_source_seconds=2383.24723075,main_context=186200,ordinary_max_context=max(contexts[m]for m in built),ordinary_max_seconds=max(v['receipt']['wall_seconds']for v in built.values()),kernel_seconds_per_module=19.39511483526002,kernel_context_seconds=2013.899729125/186200,method='measured ordinary-source p90/context; nonlinear extrapolation to measured Main; kernel max(measured four-worker per-worker average, Main context slope); estimates, not bounds')

def estimate(rebuild,contexts,model):
    source=kernel=0.;peak_context=0;reserve_seconds=4600.
    x0=model['ordinary_max_context'];y0=model['ordinary_max_seconds'];x1=model['main_context'];y1=model['main_source_seconds']
    exponent=math.log(y1/y0)/math.log(x1/x0)
    memory_worker_seconds=0.
    for m in rebuild:
        n=contexts.get(m,x1);peak_context=max(peak_context,n)
        s=max(20.,n*model['source_context_seconds_p90'])if n<=x0 else max(n*model['source_context_seconds_p90'],y0*(n/x0)**exponent)
        k=max(model['kernel_seconds_per_module'],n*model['kernel_context_seconds']);source+=s;kernel+=k
        # Capacity lower bound imposed by conservative memory reservations,
        # separate from the ideal four-worker arithmetic estimate.
        memory=min(28.,8+n*180000/(1024**3));slots=max(1,min(4,int(29.5/memory)))
        memory_worker_seconds+=(s+k)/slots
    return dict(rebuild_modules=len(rebuild),source_worker_seconds=source,kernel_worker_seconds=kernel,ideal_four_worker_seconds=(source+kernel)/4+reserve_seconds,memory_adjusted_four_worker_seconds=memory_worker_seconds+reserve_seconds,active_one_worker_seconds=source+kernel+reserve_seconds,max_import_context=peak_context,finalization_seconds=reserve_seconds,projected=True)

def run(args):
    from .volume_guard import active
    guard=active()
    if guard is None:raise ValueError('external volume required')
    guard.check(args.out,need=256*1024**2);args.out.mkdir(parents=True,exist_ok=True);began=time.monotonic()
    graph=load_graph(args.baseline_run);cone=set(json.loads((args.baseline_run/'checkpoints/proof-cone/module-cone.json').read_text())['used_root_modules'])
    db=sqlite3.connect('file:'+str(args.classification/'classification.sqlite3')+'?mode=ro',uri=True)
    flags={m:json.loads(f)for m,f in db.execute('SELECT module,flags FROM source')};classes={m:c for m,c in db.execute('SELECT module,class FROM classified')};db.close()
    overlay=registration_overlay(args.baseline_run/'baseline-cache',args.classification,args.out);overlay_flags(flags,overlay)
    db=sqlite3.connect('file:'+str(args.baseline_run/'checkpoints/measurement/source-metrics.sqlite3')+'?mode=ro',uri=True)
    mets={m:dict(modules=1,lines=l,tokens=t,bytes=z,physical_lines=p)for m,l,t,z,p in db.execute('SELECT module,lines,tokens,bytes,physical_lines FROM metrics')};db.close()
    contexts=json.loads((args.prior/'evidence/import-context-counts.json').read_text())['counts'];model=cost_model(args.prior,contexts)
    wanted={m for m in classes if not flags[m]};b={m for m in wanted if classes[m]=='B'}
    new,edited,_=graph_cut(graph,wanted);users=defaultdict(set)
    for m,deps in graph.items():
        for d in deps:users[d].add(m)
    rebuild=affected(users,edited,wanted);all_estimate=estimate(rebuild,contexts,model)
    counts=fanouts(graph,cone,b);rank=sorted(b,key=lambda m:(counts[m][0],m))
    # Stages are cumulative B fan-out prefixes. Attach an A module only when
    # every surviving non-aggregator importer is already in the deletion set.
    pure=set()
    db=sqlite3.connect('file:'+str(args.classification/'classification.sqlite3')+'?mode=ro',uri=True);pure={m for m,p in db.execute('SELECT module,pure FROM source')if p};db.close()
    variants=[];stages_out={}
    for nstages in [3,4,5]:
        cumulative=set();rows=[]
        for index in range(1,nstages+1):
            selected=set(rank[:math.ceil(len(rank)*index/nstages)])
            # Greatest A deletion fixed point under the chosen B cut. Kept
            # source modules, including flagged modules, protect dependencies.
            from .archive_modules import executable_a
            eligible_a={m for m in wanted if classes[m]=='A'}
            combined,_,_=executable_a(graph,eligible_a|selected,pure|cone)
            combined|=selected
            if index==nstages:combined=set(wanted)
            # Newly selected B can delete imports in surviving source modules;
            # A is attached only where no such extra source edit is necessary.
            _,changed,_=graph_cut(graph,combined)
            newly=combined-cumulative
            # A cumulative source candidate must rebuild from its predecessor;
            # previous deletions are not built or counted twice in the stage.
            changed_now={m for m in graph if m not in combined and set(graph[m])&newly}
            affected_now=affected(users,changed_now,combined)
            est=estimate(affected_now,contexts,model)
            rows.append(dict(stage=index,new_modules=len(newly),class_b_modules=len(selected),cumulative_modules=len(combined),edited_imports=len(changed_now),rebuild_incone=len(affected_now&cone),**est))
            stages_out[f'{nstages}-{index}']=dict(removed_modules=sorted(combined),new_modules=sorted(newly),rebuild_modules=sorted(affected_now),edited_import_modules=sorted(changed_now));cumulative=combined
        variants.append(dict(stages=nstages,rows=rows,total_ideal_four_worker_seconds=sum(x['ideal_four_worker_seconds']for x in rows),total_memory_adjusted_seconds=sum(x['memory_adjusted_four_worker_seconds']for x in rows),total_active_seconds=sum(x['active_one_worker_seconds']for x in rows),rebuild_occurrences=sum(x['rebuild_modules']for x in rows),cumulative_modules=len(cumulative)))
    atomic(args.out/'stage-module-sets.json',stages_out)
    summary=dict(total_outside=len(classes),registration_retained=totals({m for m in classes if flags[m]},mets),registration_by_class={c:totals({m for m in classes if classes[m]==c and flags[m]},mets)for c in ['A','B']},proposed_removal=totals(wanted,mets),proposed_by_class={c:totals({m for m in wanted if classes[m]==c},mets)for c in ['A','B']},all_at_once=dict(edited_import_modules=len(edited),edited_incone_modules=len(edited&cone),rebuild_incone=len(rebuild&cone),**all_estimate),staged_variants=variants,cost_model=model,wall_seconds=time.monotonic()-began,no_build=True,tier='projected',canary_modules=math.ceil(len(rebuild)*.02),rebuild_window_modules=math.ceil(len(rebuild)*.05))
    atomic(args.out/'summary.json',summary);atomic(args.out/'all-at-once-module-sets.json',dict(removed_modules=sorted(wanted),edited_import_modules=sorted(edited),edited_incone_modules=sorted(edited&cone),rebuild_modules=sorted(rebuild),ranked_class_b=rank))
    return summary

def optimize(args):
    """Find the least estimated-cost 3/4/5-stage route over declared cut points.

    This is exact dynamic programming over these boundaries, not a claim of a
    global optimum over every possible partition of thousands of modules.
    """
    from .volume_guard import active
    from .archive_modules import executable_a
    active().check(args.out,need=256*1024**2);began=time.monotonic()
    summary=json.loads((args.out/'summary.json').read_text());sets=json.loads((args.out/'all-at-once-module-sets.json').read_text());graph=load_graph(args.baseline_run)
    wanted=set(sets['removed_modules']);rank=sets['ranked_class_b'];a=wanted-set(rank)
    contexts=json.loads((args.prior/'evidence/import-context-counts.json').read_text())['counts'];model=summary['cost_model']
    db=sqlite3.connect('file:'+str(args.classification/'classification.sqlite3')+'?mode=ro',uri=True);pure={m for m,p in db.execute('SELECT module,pure FROM source')if p};db.close()
    cone=set(json.loads((args.baseline_run/'checkpoints/proof-cone/module-cone.json').read_text())['used_root_modules']);users=defaultdict(set)
    for m,deps in graph.items():
        for dep in deps:users[dep].add(m)
    boundaries=sorted({0,len(rank)}|{n for n in [1,2,3,5,10,20,50,100,200,400,800,1300,2000,3000,4000,5000]if n<len(rank)})
    prefixes=[set()]
    for at in boundaries[1:]:
        if at==len(rank):prefixes.append(wanted);continue
        selected=set(rank[:at]);attached=set();todo=list(selected);seen=set()
        while todo:
            m=todo.pop()
            if m in seen:continue
            seen.add(m)
            for dep in graph[m]:
                if dep in a:attached.add(dep);todo.append(dep)
                elif dep in selected:todo.append(dep)
        attached,_,_=executable_a(graph,attached,pure|cone|selected)
        prefixes.append(attached|selected)
    if any(not x<=y for x,y in zip(prefixes,prefixes[1:])):raise ValueError('staging deletion prefixes not monotone')
    # Precompute per-module costs once. Only small summaries for intervals are
    # retained; the 122k-member rebuild sets are not duplicated in memory.
    weights={}
    for m in graph:
        e=estimate([m],contexts,model)
        weights[m]=(e['source_worker_seconds'],e['kernel_worker_seconds'],e['memory_adjusted_four_worker_seconds']-4600)
    def interval(i,j):
        newly=prefixes[j]-prefixes[i];seeds={u for m in newly for u in users[m]};rebuild=affected(users,seeds,prefixes[j]);source=sum(weights[m][0]for m in rebuild);kernel=sum(weights[m][1]for m in rebuild)
        return dict(start_boundary=boundaries[i],end_boundary=boundaries[j],new_modules=len(newly),cumulative_modules=len(prefixes[j]),rebuild_modules=len(rebuild),rebuild_incone=len(rebuild&cone),source_worker_seconds=source,kernel_worker_seconds=kernel,ideal_four_worker_seconds=(source+kernel)/4+4600,memory_adjusted_four_worker_seconds=sum(weights[m][2]for m in rebuild)+4600,active_one_worker_seconds=source+kernel+4600)
    costs={}
    for j in range(1,len(boundaries)):
        for i in range(j):costs[i,j]=interval(i,j)
    dp={(0,0):(0.,[])};variants=[]
    for stages in range(1,6):
        for j in range(stages,len(boundaries)):
            options=[(dp[stages-1,i][0]+costs[i,j]['memory_adjusted_four_worker_seconds'],dp[stages-1,i][1]+[(i,j)])for i in range(stages-1,j)if(stages-1,i)in dp]
            if options:dp[stages,j]=min(options,key=lambda x:x[0])
        if stages>=3:
            _,route=dp[stages,len(boundaries)-1];rows=[]
            for k,(i,j)in enumerate(route,1):
                row=costs[i,j];rows.append(dict(stage=k,**row));newly=prefixes[j]-prefixes[i];seeds={u for m in newly for u in users[m]};rebuild=affected(users,seeds,prefixes[j])
                atomic(args.out/f'optimized-{stages}-stage-{k}-modules.json',dict(removed_modules=sorted(prefixes[j]),new_modules=sorted(newly),rebuild_modules=sorted(rebuild),rank_prefix=boundaries[j]))
            variants.append(dict(stages=stages,rows=rows,total_ideal_four_worker_seconds=sum(x['ideal_four_worker_seconds']for x in rows),total_memory_adjusted_seconds=sum(x['memory_adjusted_four_worker_seconds']for x in rows),total_active_seconds=sum(x['active_one_worker_seconds']for x in rows),rebuild_occurrences=sum(x['rebuild_modules']for x in rows)))
    result=dict(boundaries=boundaries,objective='minimum summed memory-adjusted four-worker estimate over declared fan-out prefix boundaries',variants=variants,prefix_estimates=[costs[0,j]for j in range(1,len(boundaries))],wall_seconds=time.monotonic()-began,no_build=True,all_registration_modules_retained=True)
    atomic(args.out/'optimized-stages.json',result);return result

def recommend(args):
    """Largest recorded low-fan-out prefix admitted even at one active worker."""
    from .archive_modules import executable_a
    from .volume_guard import active
    active().check(args.out,need=256*1024**2)
    graph=load_graph(args.baseline_run);sets=json.loads((args.out/'all-at-once-module-sets.json').read_text());overlay=json.loads((args.out/'registration-overlay.json').read_text());wanted=set(sets['removed_modules']);rank=sets['ranked_class_b'];a=wanted-set(rank)
    cone=set(json.loads((args.baseline_run/'checkpoints/proof-cone/module-cone.json').read_text())['used_root_modules']);db=sqlite3.connect('file:'+str(args.classification/'classification.sqlite3')+'?mode=ro',uri=True);pure={m for m,p in db.execute('SELECT module,pure FROM source')if p};db.close()
    contexts=json.loads((args.prior/'evidence/import-context-counts.json').read_text())['counts'];model=json.loads((args.out/'summary.json').read_text())['cost_model'];prior_plan=args.prior/'candidates/A005-source-restored/records/plan.json';old=set(json.loads(prior_plan.read_text())['removed_modules']);keep_prior=old&wanted
    users=defaultdict(set)
    for m,deps in graph.items():
        for d in deps:users[d].add(m)
    candidates=[];chosen=None
    for boundary in sorted({len(rank)}|{n for n in [1,2,3,5,10,20,50,100,200,400,800,1300,2000,3000,4000,5000]if n<len(rank)}):
        selected=set(rank[:boundary]);attached=set();todo=list(selected);seen=set()
        while todo:
            m=todo.pop()
            if m in seen:continue
            seen.add(m)
            for dep in graph[m]:
                if dep in a:attached.add(dep);todo.append(dep)
                elif dep in selected:todo.append(dep)
        # A previous cut can have removed an instance-bearing module together
        # with its helpers. Restoring that module also restores the import
        # protection of its prerequisites; never force old helper cuts through
        # this fixpoint merely to preserve a previous headline count.
        attached,_,_=executable_a(graph,attached|keep_prior,pure|cone|selected)
        removed=attached|selected
        if boundary==len(rank):removed=set(wanted)
        seeds={u for m in removed for u in users[m]};rebuild=affected(users,seeds,removed);cost=estimate(rebuild,contexts,model)
        row=dict(prefix=boundary,removed_modules=len(removed),**cost,admitted=cost['active_one_worker_seconds']<10*86400)
        candidates.append(row)
        if row['admitted']:chosen=(row,removed)
    if chosen is None:
        result=dict(admitted=False,candidates=candidates,reason='no recorded prefix fits ten days at one active worker');atomic(args.out/'recommended.json',result);return result
    row,removed=chosen
    db=sqlite3.connect('file:'+str(args.baseline_run/'checkpoints/measurement/source-metrics.sqlite3')+'?mode=ro',uri=True);mets={m:dict(modules=1,lines=l,tokens=t,bytes=z,physical_lines=p)for m,l,t,z,p in db.execute('SELECT module,lines,tokens,bytes,physical_lines FROM metrics')};db.close()
    plan=make_plan(args.baseline_run/'baseline-cache',args.baseline_run,args.classification,removed,mets,overlay)
    actual=estimate(plan['rebuild_modules'],contexts,model)
    if actual['active_one_worker_seconds']>=10*86400:raise ValueError('final exact plan exceeds time admission')
    output=args.out/'recommended-plan.json';atomic(output,plan)
    result=dict(admitted=True,prefix=row['prefix'],class_b_modules=row['prefix'],class_a_modules=len(removed)-row['prefix'],estimate=actual,canary_modules=math.ceil(len(plan['rebuild_modules'])*.02),window_modules=math.ceil(len(plan['rebuild_modules'])*.05),projected_net_removal=plan['projected_net_removal'],restored_from_A005_for_registration=sorted(old-wanted),restored_prior_prerequisites=sorted(keep_prior-removed),prior_unflagged_cuts_retained=len(keep_prior&removed),unplanned_class_b=len(rank)-row['prefix'],plan=str(output),plan_sha256=sha(output),registration_overlay_sha256=sha(args.out/'registration-overlay.json'),prior_plan_sha256=sha(prior_plan),candidates=candidates,policy='bounded prefix only; complete class-B route is not admitted; one candidate worker even when user active; no automatic larger successor')
    atomic(args.out/'recommended.json',result);return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['baseline-run','classification','prior','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--optimize',action='store_true')
    p.add_argument('--recommend',action='store_true')
    a=p.parse_args();r=recommend(a)if a.recommend else optimize(a)if a.optimize else run(a);print(json.dumps({k:v for k,v in r.items()if k not in ('staged_variants','variants','candidates','prefix_estimates')}),flush=True)

if __name__=='__main__':main()
