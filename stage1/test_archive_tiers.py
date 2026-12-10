import unittest
from .archive_components import components
from .archive_cut import required_coverage


class ArchiveTierFixtures(unittest.TestCase):
    def test_owner_cone_plus_rebuilt_excludes_removed_and_unused(self):
        self.assertEqual(required_coverage({'T','H','Agg','Gone','Unused'},{'T','H'},{'Gone'},{'Agg','T'}),{'T','H','Agg'})
        self.assertEqual(required_coverage({'T','Gone'},{'T','Gone'},{'Gone'},{'T'}),{'T'})
        with self.assertRaises(ValueError):required_coverage({'T'},{'Other'},set(),set())
        with self.assertRaises(ValueError):required_coverage({'T'},{'T'},{'T'},{'T'})

    def test_components_delete_whole_chain_but_keep_external_source_dependency(self):
        graph={'Main':['Agg','B'],'Agg':['Dead'],'Dead':['Leaf'],'Leaf':[],'B':['Held'],'Held':['HeldLeaf'],'HeldLeaf':[]}
        groups,_=components(graph,{'Dead','Leaf','Held','HeldLeaf'},{'Agg'})
        safe=[c for c in groups if c['eligible']];bad=[c for c in groups if not c['eligible']]
        self.assertEqual(len(safe),1);self.assertEqual(safe[0]['members'],['Dead','Leaf'])
        self.assertEqual(safe[0]['edited_aggregators'],['Agg'])
        self.assertEqual(bad[0]['members'],['Held','HeldLeaf']);self.assertEqual(bad[0]['blockers'],['B'])

    def test_pure_aggregators_do_not_join_unrelated_deletion_components(self):
        groups,_=components({'Main':['Agg'],'Agg':['A','B'],'A':[],'B':[]},{'A','B'},{'Agg'})
        self.assertEqual(len(groups),2);self.assertTrue(all(c['eligible']for c in groups))

    def test_source_reference_restore_is_whole_component_and_ignores_helper_only_copy(self):
        from .archive_components import referenced_components
        import json
        groups=[dict(id='D',members=['D','Leaf'])]
        ref=lambda n:json.dumps({'c':{'m':'D','n':n}})
        data={'Survivor':dict(version=5,module='Survivor',references={ref('foo'):{'usages':[[2,3,2,6,'user']]},ref('foo.eq_1'):{'usages':[[4,1,4,9,'other']]}})}
        selected,evidence=referenced_components({'D','Leaf'},{'D':{'foo'}},data,groups)
        self.assertEqual(selected,{'D'});self.assertEqual(len(evidence),1);self.assertEqual(evidence[0]['line'],3)
        self.assertEqual(evidence[0]['source_command'],'user')

    def test_retained_dependency_does_not_hold_its_deletable_user(self):
        groups,_=components({'Main':['B','Agg'],'B':['Held'],'Agg':['Dead'],'Dead':['Held'],'Held':[]},{'Dead','Held'},{'Agg'})
        safe={m for c in groups if c['eligible']for m in c['members']}
        self.assertEqual(safe,{'Dead'})

    def test_parallel_admission_retains_aggregate_headroom(self):
        from .archive_parallel import worker_admission,GIB
        self.assertEqual(worker_admission(4,9*GIB,1*GIB),3)
        self.assertEqual(worker_admission(4,7.25*GIB,.5*GIB),4)
        self.assertEqual(worker_admission(3,10*GIB,1*GIB),2)
        self.assertEqual(worker_admission(0,9*GIB,1*GIB),0)
        self.assertEqual(worker_admission(4,40*GIB,1*GIB),0)
        with self.assertRaises(ValueError):worker_admission(5,9*GIB,1*GIB)


class ArchiveParallelEvidenceFixtures(unittest.TestCase):
    def test_memory_backoff_does_not_repeat_an_unfit_single_worker(self):
        from .archive_parallel import memory_backoff,GIB
        from .runtime import BudgetExceeded
        self.assertIsNone(memory_backoff(4,29*GIB))
        self.assertEqual(memory_backoff(4,31*GIB),3)
        self.assertEqual(memory_backoff(2,31*GIB),1)
        with self.assertRaisesRegex(BudgetExceeded,'single replay worker'):memory_backoff(1,31*GIB)

    def test_interrupted_prefix_commits_only_completed_stock_checks(self):
        import tempfile,json,sqlite3
        from pathlib import Path
        from .archive_parallel import commit_prefix
        from .archive_kernel import script,BEGIN,OK,STOCK_SHA
        from .archive_cut import valid_replay
        from .runtime import sha
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);source=root/'check.lean';output=root/'check.markers';stdout=root/'check.stdout';checkpoint=root/'check.checkpoint.json'
            source.write_text(script(['A','B'],marker_output=output));output.write_text(BEGIN+'A\n'+OK+'A\n'+BEGIN+'B\n');stdout.write_text('')
            launch=dict(modules=['A','B'],source=str(source),source_sha256=sha(source),output=str(output),stdout=str(stdout),checkpoint=str(checkpoint),module_sha256={'A':'a','B':'b'},stock_checker_source_sha256=STOCK_SHA)
            db=sqlite3.connect(':memory:');db.execute('CREATE TABLE checked(module TEXT PRIMARY KEY,sha TEXT,receipt TEXT)')
            self.assertEqual(commit_prefix(launch,'deadline',None,db),['A'])
            self.assertEqual(db.execute('SELECT module FROM checked').fetchall(),[('A',)])
            self.assertTrue(valid_replay(checkpoint,'A','a'));self.assertFalse(valid_replay(checkpoint,'B','b'))
            source.write_text('fake markers only')
            with self.assertRaisesRegex(ValueError,'script changed'):commit_prefix(launch,'deadline',None,db)
            db.close()


import os
@unittest.skipUnless(os.getenv('STAGE1_TEST_ARCHIVE_NATIVE')=='1','requires pinned 4.33.1')
class ArchiveParallelNativeFixtures(unittest.TestCase):
    def test_parallel_replay_pause_lock_resume_and_idempotent_checkpoint(self):
        import argparse,datetime,fcntl,json,sqlite3,tempfile,threading,time
        from pathlib import Path
        from .archive_parallel import run
        from .archive_kernel import ArchiveRunner,STOCK_SHA
        from .archive_cut import configure,valid_replay
        from .runtime import atomic,sha
        root=Path(tempfile.mkdtemp(prefix='stage1-433-parallel-')).resolve();project=root/'project';(project/'src').mkdir(parents=True)
        toolchain=Path(os.environ['LEAN_SYSROOT']);(project/'lean-toolchain').write_text('leanprover/lean4:v4.33.1\n')
        artifacts=project/'.lake/build/lib/lean';artifacts.mkdir(parents=True)
        evidence=root/'compile';evidence.mkdir();runner=ArchiveRunner(evidence,180)
        configure(project,toolchain);names=['Tiny'+str(i)for i in range(4)]
        for i,m in enumerate(names):
            (project/'src'/f'{m}.lean').write_text(f'theorem tiny{i} : True := True.intro\n')
            runner.run('compile-parallel-fixture',[str(toolchain/'bin/lean'),'--root=src','-o',str(artifacts/(m+'.olean')),'src/'+m+'.lean'],project)
        baseline=root/'baseline';measurement=baseline/'checkpoints/measurement';copy=baseline/'checkpoints/native-copy';kernel=baseline/'checkpoints/kernel';cone=baseline/'checkpoints/proof-cone'
        for p in [measurement,copy,kernel,cone]:p.mkdir(parents=True)
        atomic(measurement/'module-closure.json',dict(root_closure=names,dependency_closure=['Init']))
        db=sqlite3.connect(measurement/'imports.sqlite3');db.execute('CREATE TABLE modules(name TEXT,imports TEXT)');db.executemany('INSERT INTO modules VALUES (?,?)',[(m,json.dumps(['Init']))for m in names]+[('Init','[]')]);db.commit();db.close()
        atomic(cone/'module-cone.json',dict(used_root_modules=names))
        (copy/'copy-manifest.sha256').write_text('tiny fixture manifest\n')
        db=sqlite3.connect(copy/'copy.sqlite3');db.execute('CREATE TABLE files(path TEXT,sha TEXT)');db.executemany('INSERT INTO files VALUES (?,?)',[('.lake/build/lib/lean/'+m+'.olean',sha(artifacts/(m+'.olean')))for m in names]);db.commit();db.close()
        db=sqlite3.connect(kernel/'kernel.sqlite3');db.execute('CREATE TABLE checked(module TEXT PRIMARY KEY,sha TEXT,receipt TEXT)');db.commit();db.close()
        atomic(kernel/'identity.json',dict(project=str(project),checker_source_sha256=STOCK_SHA,compiler_sha256=sha(toolchain/'bin/lean'),copy_manifest_sha256=sha(copy/'copy-manifest.sha256'),module_closure_sha256=sha(measurement/'module-closure.json')))
        control=root/'control.json';atomic(control,dict(workers=0));out=root/'replay';errors=[];observed=[]
        def unpause():
            try:
                until=time.monotonic()+40
                while time.monotonic()<until:
                    p=out/'progress.json'
                    if p.exists()and json.loads(p.read_text())['status']=='paused':break
                    time.sleep(.05)
                else:raise AssertionError('coordinator never reported drained pause')
                lock=(Path(os.environ['STAGE1_EXTERNAL_VOLUME'])/'stage2-runs/fold-s2-1205/heavy.lock').open('a')
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);observed.append('lock released');fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
                atomic(control,dict(workers=4))
            except BaseException as e:errors.append(str(e));atomic(control,dict(workers=4))
        thread=threading.Thread(target=unpause);thread.start()
        args=argparse.Namespace(project=project,baseline_run=baseline,toolchain=toolchain,out=out,until_utc=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=180)).isoformat(),control=control,publication=[],workers=4,worker_reserve_gib=1,chunk_size=1,chunk_seconds=60)
        result=run(args);thread.join();self.assertEqual(errors,[]);self.assertEqual(observed,['lock released']);self.assertEqual(result['checked_modules'],4);self.assertEqual(result['status'],'complete');self.assertEqual(result['peak_workers'],4);self.assertLess(result['peak_rss_bytes'],32*1024**3)
        db=sqlite3.connect(kernel/'kernel.sqlite3');rows=db.execute('SELECT module,sha,receipt FROM checked').fetchall();db.close()
        self.assertEqual(len(rows),4)
        for m,d,r in rows:self.assertTrue(valid_replay(Path(r),m,d))
        again=run(args);self.assertEqual(again['checked_modules'],4);self.assertEqual(again['new_modules'],0)
        from .archive_rebuilt import replay_chunks
        e=root/'rebuilt';e.mkdir();r=ArchiveRunner(e,180)
        result=replay_chunks(project,toolchain,e,dict(rebuild_modules=names,topological_rebuild=names),r,chunk_size=2)
        self.assertEqual(len(result['chunks']),2)
        for m in names:self.assertTrue(valid_replay(e/'rebuilt-replay.json',m,sha(artifacts/(m+'.olean'))))
        first=Path(result['chunks'][0]['path']);child=json.loads(first.read_text());Path(child['output']).write_text('tampered marker')
        self.assertFalse(valid_replay(e/'rebuilt-replay.json',names[0],sha(artifacts/(names[0]+'.olean'))))



class ArchivePublicationPolicyFixtures(unittest.TestCase):
    def test_publication_refuses_input_overlap_before_creating_output(self):
        from .archive_tiers import validate_publication_paths
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);source=root/'source';source.mkdir();out=source/'new-publication'
            with self.assertRaisesRegex(ValueError,'separate from inputs'):
                validate_publication_paths(source,root/'records',root/'baseline',out,root/'toolchain')
            self.assertFalse(out.exists())
            with self.assertRaises(ValueError):
                validate_publication_paths(source,root/'records',root/'baseline',root/'toolchain/new',root/'toolchain')
            validate_publication_paths(source,root/'records',root/'baseline',root/'publication',root/'toolchain')

    def test_partial_coverage_is_labelled_and_upgrades_only_at_zero_mismatch(self):
        from .archive_tiers import tier_for
        checks=dict(build=True,exact_source_plan=True,compiled_inventory=True,rebuilt_kernel_replay=True,axiom_audit=True,exact_statement_diff=True)
        self.assertEqual(tier_for(checks,dict(complete=False,mismatches=[])),'rebuilt-kernel')
        self.assertEqual(tier_for(checks,dict(complete=True,mismatches=[])),'kernel')
        with self.assertRaises(ValueError):tier_for(checks,dict(complete=False,mismatches=['Changed']))
        with self.assertRaises(ValueError):tier_for({'build':True},dict(complete=True,mismatches=[]))
        with self.assertRaises(ValueError):tier_for(dict(checks,rebuilt_kernel_replay=False),dict(complete=True,mismatches=[]))

    def test_auto_upgrade_waits_for_every_unchanged_owner_receipt(self):
        import tempfile,json,sqlite3
        from pathlib import Path
        from unittest.mock import patch
        from .archive_tiers import upgrade_if_ready
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);pub=root/'publication';pub.mkdir();baseline=root/'baseline';(baseline/'checkpoints/proof-cone').mkdir(parents=True);records=root/'records';records.mkdir()
            (pub/'result.json').write_text(json.dumps(dict(tier='rebuilt-kernel',workspace=str(root/'work'),baseline_run=str(baseline),component_records=str(records))))
            (records/'plan.json').write_text(json.dumps(dict(removed_modules=['Gone'],rebuild_modules=['Rebuilt'])))
            (baseline/'checkpoints/proof-cone/module-cone.json').write_text(json.dumps(dict(used_root_modules=['Owner','Rebuilt'])))
            db=sqlite3.connect(':memory:');db.execute('CREATE TABLE checked(module TEXT)')
            with patch('stage1.archive_tiers.publish',return_value=dict(tier='kernel'))as promote:
                self.assertFalse(upgrade_if_ready(pub,root/'toolchain',None,db));promote.assert_not_called()
                db.execute('INSERT INTO checked VALUES (?)',('Owner',))
                self.assertTrue(upgrade_if_ready(pub,root/'toolchain',None,db));promote.assert_called_once()
            db.close()


class ArchiveInventoryFixtures(unittest.TestCase):
    def test_private_numeric_source_anchor_never_becomes_a_public_helper(self):
        from .archive_inventory import typed_source_anchors,diff_records
        anchors=typed_source_anchors([dict(module='M.Sub',source_names=['foo','_private.M.Sub.0.foo.eq_1'])])
        key=('_private','M','Sub',0,'foo','eq_1')
        self.assertIn(key,anchors)
        row=dict(key=list(key),kind='theorem',typeHash='type')
        events,bad=diff_records({'M.Sub':[row]},{'M.Sub':[]},{k:[None]for k in anchors})
        self.assertFalse(events);self.assertIn('M.Sub',bad)

    def test_retained_generated_change_is_recorded_and_source_stays_exact(self):
        from .archive_inventory import diff_records
        source=dict(key=['foo'],kind='theorem',typeHash='type')
        helper=dict(key=['foo','eq_1'],kind='theorem',typeHash='old')
        changed=dict(helper,typeHash='new')
        events,bad=diff_records({'M':[source,helper]},{'M':[source,changed]},{('foo',):[None]})
        self.assertFalse(bad);self.assertEqual(len(events),1);self.assertEqual(events[0]['family'],'eq_1')
        _,bad=diff_records({'M':[source]},{'M':[]},{('foo',):[None]})
        self.assertIn('M',bad)

    def test_generated_looking_authored_anchor_and_unknown_are_not_excused(self):
        from .archive_inventory import diff_records
        row=dict(key=['foo','eq_1'],kind='theorem',typeHash='source')
        events,bad=diff_records({'M':[row]},{'M':[]},{('foo',):[None],('foo','eq_1'):[None]})
        self.assertFalse(events);self.assertIn('M',bad)
        events,bad=diff_records({'M':[dict(key=['unknown'],kind='def',typeHash='x')]},{'M':[]},{})
        self.assertFalse(events);self.assertIn('M',bad)
