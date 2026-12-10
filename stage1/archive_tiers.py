"""Archive-only publication: rebuilt-kernel, then automatic kernel acceptance."""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import time
from .adapter import AXIOMS
from .archive import TARGETS
from .archive_cut import audit_helper, coverage, require_pin, source_check, valid_replay
from .archive_kernel import ArchiveRunner,STOCK_SHA
from .runtime import atomic,sha
from .volume_guard import active


def tier_for(checks, coverage):
    required={'build','exact_source_plan','compiled_inventory','rebuilt_kernel_replay','axiom_audit','exact_statement_diff'}
    if not required<=checks.keys()or not all(checks.values()):raise ValueError('mandatory rebuilt-kernel check incomplete')
    if coverage['mismatches']:raise ValueError('baseline replay mismatch blocks publication')
    return 'kernel'if coverage['complete']else'rebuilt-kernel'


def validate(project, records, output, toolchain, runner):
    plan=json.loads((records/'plan.json').read_text());rebuild=set(plan['rebuild_modules'])
    require_pin(project,toolchain,runner)
    if sha(toolchain/'src/lean/LeanChecker.lean')!=STOCK_SHA:raise ValueError('stock checker pin differs')
    built=json.loads((records/'build-progress.json').read_text())
    if not built.get('complete')or set(built['modules'])!=rebuild:raise ValueError('planned build incomplete')
    for m,b in built['modules'].items():
        runner.check(output)
        if b['receipt']['exit_code']or b['receipt'].get('stopped'):raise ValueError('failed build receipt')
        if sha((project/'src'/Path(*m.split('.'))).with_suffix('.lean'))!=b['source_sha256']:raise ValueError('built source changed')
        for rel,digest in b['outputs'].items():
            if not (project/rel).resolve().is_relative_to(project.resolve())or sha(project/rel)!=digest:raise ValueError('built output changed')
    checked=source_check(project,records,plan,runner)
    replay=json.loads((records/'rebuilt-replay.json').read_text())
    if not replay.get('complete')or set(replay['checked'])!=rebuild or set(replay['module_sha256'])!=rebuild:raise ValueError('rebuilt replay incomplete')
    for m in rebuild:
        d=sha((project/'.lake/build/lib/lean'/Path(*m.split('.'))).with_suffix('.olean'))
        if not valid_replay(records/'rebuilt-replay.json',m,d):raise ValueError('rebuilt replay receipt differs')
    audits=json.loads((records/'target-gates.json').read_text())
    helper,digest=audit_helper(output,runner)
    if audits['helper_source_sha256']!=digest or sha(Path(audits['helper']))!=digest:raise ValueError('audit helper changed')
    rows={}
    for label in ['baseline','candidate']:
        r=audits['results'][label];receipt=r['receipt'];raw=Path(receipt['argv'][-1])
        if receipt['exit_code']or receipt.get('stopped')or sha(raw)!=r['sha256']:raise ValueError('target audit receipt differs')
        actual={t['name']:t for t in json.loads(raw.read_text())['targets']}
        if actual!=r['targets']or set(actual)!=set(TARGETS)or any(set(t['axioms'])-AXIOMS for t in actual.values()):raise ValueError('missing target or forbidden axiom')
        rows[label]=actual
    if any((rows['baseline'][n]['type'],rows['baseline'][n]['module'])!=(rows['candidate'][n]['type'],rows['candidate'][n]['module'])for n in TARGETS):raise ValueError('exact statement changed')
    inventory=json.loads((records/'compiled-inventory-audit.json').read_text())
    if not inventory.get('complete')or inventory.get('unplanned_source_changes'):raise ValueError('compiled inventory incomplete or source changes unplanned')
    if 'plan_sha256'in inventory and inventory['plan_sha256']!=sha(records/'plan.json'):raise ValueError('compiled inventory plan differs')
    if 'candidate_compiled_sha256'in inventory:
        for m,d in inventory['candidate_compiled_sha256'].items():
            if sha((project/'.lake/build/lib/lean'/Path(*m.split('.'))).with_suffix('.olean'))!=d:raise ValueError('compiled inventory input changed')
    if(records/'audit-inputs.json').exists():
        expected=dict(plan_sha256=sha(records/'plan.json'),outputs={m:b['outputs']for m,b in built['modules'].items()})
        if json.loads((records/'audit-inputs.json').read_text())!=expected:raise ValueError('target audit input changed')

    checks=dict(build=True,exact_source_plan=checked['passed'],compiled_inventory=True,rebuilt_kernel_replay=True,axiom_audit=True,exact_statement_diff=True)
    files=['plan.json','build-progress.json','source-edit-audit.json','rebuilt-replay.json','target-gates.json']
    if(records/'compiled-inventory-audit.json').exists():files.append('compiled-inventory-audit.json')
    for optional in ['audit-inputs.json','inventory-plan.json']:
        if(records/optional).exists():files.append(optional)
    return plan,checks,{n:sha(records/n)for n in files}


def validate_publication_paths(project,records,baseline_run,output,toolchain=None):
    inputs=[project,records,baseline_run]+([toolchain]if toolchain else [])
    if any(output.resolve()==p.resolve()or p.resolve()in output.resolve().parents or output.resolve()in p.resolve().parents for p in inputs):
        raise ValueError('publication must be separate from inputs')


def publish(project,records,baseline_run,output,toolchain,runner):
    guard=active()
    if guard is None:raise ValueError('guarded external volume required')
    for p in [project,records,baseline_run,output]:guard.check(p)
    validate_publication_paths(project,records,baseline_run,output,toolchain)
    old=json.loads((output/'result.json').read_text())if(output/'result.json').exists()else None
    if old and (old['workspace']!=str(project.resolve())or old['component_records']!=str(records.resolve())or old['baseline_run']!=str(baseline_run.resolve())):
        raise ValueError('existing publication belongs to other inputs')
    output.mkdir(exist_ok=True,parents=True);(output/'events').mkdir(exist_ok=True)
    plan,checks,hashes=validate(project,records,output,toolchain,runner)
    cov=coverage(project,baseline_run,records,plan,runner);tier=tier_for(checks,cov)
    old=json.loads((output/'result.json').read_text())if(output/'result.json').exists()else None
    if old and (old['workspace']!=str(project.resolve())or old['component_hashes']!=hashes):raise ValueError('published proof components changed')
    if old and old['tier']=='kernel'and tier!='kernel':raise ValueError('accepted coverage regressed')
    saving=dict(plan['projected_net_removal'])
    inventory=records/'compiled-inventory-audit.json'
    if inventory.exists():data=json.loads(inventory.read_text());saving['compiled_records']=data.get('net_record_reduction',data['removed_record_occurrences'])
    zero={k:0 for k in saving}
    result=dict(published=True,tier=tier,accepted=tier=='kernel',gate_passed=True,full_gate_passed=tier=='kernel',baseline_replay_pending=tier!='kernel',workspace=str(project.resolve()),component_records=str(records.resolve()),baseline_run=str(baseline_run.resolve()),
        checks=checks,coverage=cov,savings=saving,accepted_savings=saving if tier=='kernel'else zero,
        rebuilt_kernel_savings=saving if tier=='rebuilt-kernel'else zero,component_hashes=hashes,
        observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),policy='archive-proof-owner-plus-rebuilt-v1')
    link=output/'work'
    if link.is_symlink():
        if link.resolve()!=project.resolve():raise ValueError('published workspace link differs')
    elif link.exists():raise ValueError('publication work path is not a symlink')
    else:link.symlink_to(os.path.relpath(project,output),target_is_directory=True)
    event=dict(result,event='upgrade'if old and old['tier']!=tier else'coverage-refresh'if old else'publish',previous_tier=old['tier']if old else None)
    atomic(output/'events'/(str(time.time_ns())+'.json'),event);atomic(output/'result.json',result)
    return result


def upgrade_if_ready(publication,toolchain,runner,db):
    old=json.loads((publication/'result.json').read_text())
    if old['tier']=='kernel':return False
    baseline=Path(old['baseline_run']);records=Path(old['component_records']);plan=json.loads((records/'plan.json').read_text())
    required=set(json.loads((baseline/'checkpoints/proof-cone/module-cone.json').read_text())['used_root_modules'])-set(plan['removed_modules'])-set(plan['rebuild_modules'])
    have={r[0]for r in db.execute('SELECT module FROM checked')}
    if not required<=have:return False
    result=publish(Path(old['workspace']),records,baseline,publication,toolchain,runner)
    return result['tier']=='kernel'


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['project','records','baseline-run','out','toolchain']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--seconds',type=int,default=300);a=p.parse_args(argv);guard=active()
    if guard is None:raise ValueError('external volume required')
    guard.check(a.out);validate_publication_paths(a.project,a.records,a.baseline_run,a.out,a.toolchain)
    lock=(Path(os.environ['STAGE1_EXTERNAL_VOLUME'])/'stage2-runs/fold-s2-1205/heavy.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    a.out.mkdir(parents=True,exist_ok=True)
    runner=ArchiveRunner(a.out,a.seconds);runner.rss_limit_kib=30*1024**2
    result=publish(a.project,a.records,a.baseline_run,a.out,a.toolchain,runner)
    print(json.dumps({k:v for k,v in result.items()if k not in ['component_hashes','coverage']}),flush=True)


if __name__=='__main__':main()
