"""Checkpoint integrity and explicit archive-adapter boundaries."""
import json
from pathlib import Path
import tempfile
import unittest
import os
import subprocess
import sys
import shutil
import sqlite3
import hashlib
from unittest.mock import Mock
from unittest.mock import patch
from argparse import Namespace

from .adapter import PIN433, Lean433, adapter_for
from .archive import copy_tree, module_closure, import_index, verify_receipts
from .runtime import Runner
from .archive_kernel import ArchiveRunner, completed, script, BEGIN, OK
from .runtime import BudgetExceeded


class ArchiveFixtures(unittest.TestCase):
    def test_calendar_deadline_stops_after_sleep_even_if_monotonic_budget_remains(self):
        with patch.object(Runner,'__init__',return_value=None), patch('stage1.archive_kernel.time.time',return_value=100):
            runner=ArchiveRunner(Path('/unused'),60)
        with patch('stage1.archive_kernel.time.time',return_value=161), patch.object(Runner,'check') as parent:
            with self.assertRaisesRegex(BudgetExceeded,'wall-clock deadline'):
                runner.check(Path('/unused'))
            parent.assert_not_called()

    def test_calendar_guard_keeps_the_existing_resource_checks(self):
        runner=ArchiveRunner.__new__(ArchiveRunner);runner.utc_deadline=160
        with patch('stage1.archive_kernel.time.time',return_value=101), patch.object(Runner,'check') as parent:
            runner.check(Path('/unused'))
            parent.assert_called_once_with(Path('/unused'))

    def test_partial_kernel_chunk_accepts_only_an_ordered_completed_prefix(self):
        text=BEGIN+'A\n'+OK+'A\n'+BEGIN+'B\n'
        self.assertEqual(completed(text,['A','B']),(['A'],'B'))
        with self.assertRaisesRegex(ValueError,'matching start'):
            completed(OK+'A\n',['A'])
        with self.assertRaisesRegex(ValueError,'unexpected stock replay start'):
            completed(BEGIN+'B\n',['A','B'])
        with self.assertRaisesRegex(ValueError,'matching start'):
            completed(BEGIN+'A\n'+OK+'A\n'+OK+'A\n',['A'])

    def test_stock_replay_script_rejects_source_injection(self):
        self.assertIn('replayFromImports module.toName',script(['A.B']))
        with self.assertRaisesRegex(ValueError,'invalid stock replay module'):
            script(['A\nIO.FS.removeFile "baseline"'])

    def test_exact_pin_and_no_accidental_full_tier_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'lean-toolchain').write_text(PIN433+'\n')
            runner=Mock();runner.evidence=root
            adapter=adapter_for(root,runner,None,['proof'],'kernel')
            self.assertIsInstance(adapter,Lean433)
            self.assertEqual(adapter.commit,'819816b2e0a3bf405af45ae5c7af2491d8f5bee6')
            adapter.gate_preflight(root)
            # This pure control exercises protocol selection, not native body identity.
            with patch('stage1.dependency_audit.audit_pair', return_value={'passed': True}):
                self.assertEqual(adapter.compare(root,root,{}, {},{})['comparator']['status'],'not run')
            adapter.tier='full'
            with self.assertRaisesRegex(ValueError,'kernel tier only'):adapter.gate_preflight(root)
            adapter.tier='kernel';adapter.nanoda='/tool'
            with self.assertRaisesRegex(ValueError,'not integrated'):adapter.gate_preflight(root)

    def test_copy_checkpoints_reuse_and_detect_uncheckpointed_damage(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);src=root/'source';dst=root/'copy';e=root/'records'
            src.mkdir();e.mkdir();(src/'a').write_bytes(b'proof\x00data')
            (src/'b').symlink_to('a')
            runner=Mock(external=None,peak=0,minimum_free_bytes=100_000_000_000)
            result=copy_tree(src,dst,e,runner,chunk=1)
            self.assertTrue(result['complete'])
            self.assertEqual((dst/'a').read_bytes(),(src/'a').read_bytes())
            self.assertEqual((dst/'b').readlink(),Path('a'))
            result=copy_tree(src,dst,e,runner,chunk=1)
            self.assertEqual(result['invocation_copied'],0)
            (dst/'a').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'destination differs'):
                copy_tree(src,dst,e,runner,chunk=1)

    def test_copy_never_follows_a_link_outside_the_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);src=root/'source';e=root/'records';src.mkdir();e.mkdir()
            (root/'protected').write_text('keep')
            (src/'escape').symlink_to('../protected')
            runner=Mock(external=None,peak=0,minimum_free_bytes=100_000_000_000)
            with self.assertRaisesRegex(ValueError,'external symlink'):
                copy_tree(src,root/'copy',e,runner)
            self.assertEqual((root/'protected').read_text(),'keep')

    def test_compiled_closure_is_transitive_and_missing_edges_fail_closed(self):
        graph={'Main':['Shared'],'Shared':['Init'],'Init':[], 'Unused':[]}
        self.assertEqual(module_closure(graph,['Main']),{'Main','Shared','Init'})
        with self.assertRaisesRegex(ValueError,'missing compiled imports'):
            module_closure({'Main':['missing']},['Main'])

    def test_import_resume_rejects_a_different_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'lean-toolchain').write_text(PIN433+'\n')
            reader=root/'reader';reader.write_bytes(b'changed reader')
            (root/'imports-identity.json').write_text(json.dumps(dict(
                project=str(root),toolchain=str(root),reader_sha256='old hash')))
            with self.assertRaisesRegex(ValueError,'checkpoint identity changed'):
                import_index(root,root,reader,root,Mock())

    def test_receipt_cross_check_rejects_a_cache_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);src=root/'source';src.mkdir();e=root/'records';e.mkdir()
            binary=src/'.lake/build/lib/lean/M.olean';binary.parent.mkdir(parents=True)
            binary.write_bytes(b'compiled data')
            (src/'M.lean').write_text('theorem m : True := True.intro\n')
            runner=Mock(external=None,peak=0,minimum_free_bytes=100_000_000_000)
            copy_tree(src,root/'copy',e,runner)
            cache=root/'cache.sqlite3';db=sqlite3.connect(cache)
            db.execute('CREATE TABLE completed(name TEXT PRIMARY KEY,state TEXT)')
            record={'outputs':{'/old/lean/.lake/build/lib/lean/M.olean':hashlib.sha256(binary.read_bytes()).hexdigest()}}
            db.execute('INSERT INTO completed VALUES (?,?)',('M',json.dumps(record)));db.commit()
            manifest=root/'original.json';manifest.write_text(json.dumps(dict(
                file_hashes={'M.lean':hashlib.sha256((src/'M.lean').read_bytes()).hexdigest()},archive_sha256='archive pin')))
            self.assertTrue(verify_receipts(root/'copy',e,cache,manifest,e,runner)['passed'])
            record['outputs']['/old/lean/.lake/build/lib/lean/M.olean']='unexpected hash'
            db.execute('UPDATE completed SET state=?',(json.dumps(record),));db.commit();db.close()
            with self.assertRaisesRegex(ValueError,'archive identity mismatches'):
                verify_receipts(root/'copy',e,cache,manifest,e,runner)


@unittest.skipUnless(os.getenv('STAGE1_TEST_ARCHIVE_NATIVE')=='1',
                     'requires the pinned 4.33.1 native toolchain')
class ArchiveNativeFixtures(unittest.TestCase):
    def test_scheduled_cone_matches_imported_generated_owners(self):
        from .archive import compile_reader as headers_reader, source_measure
        from .archive_cone import run as cone_run
        root=Path(tempfile.mkdtemp(prefix='stage1-433-cone-')).resolve()
        project=root/'project';(project/'src').mkdir(parents=True)
        (project/'lean-toolchain').write_text(PIN433+'\n')
        (project/'lakefile.toml').write_text('name = "coneprobe"\nsrcDir = "src"\n'
            'defaultTargets = ["Main"]\n[[lean_lib]]\nname = "Main"\n'
            'roots = ["Base", "Left", "Right", "Main"]\n')
        (project/'src/Base.lean').write_text('import Lean\ndef demo (n : Nat) : Nat := n\n')
        for side in ['Left','Right']:
            (project/f'src/{side}.lean').write_text('import Base\n'
                f'theorem proof{side} (a b : Nat) (h : a = b) : demo a = demo b := demo.congr_simp a b h\n')
        (project/'src/Main.lean').write_text('import Left\nimport Right\n')
        evidence=root/'evidence';evidence.mkdir();runner=Runner(evidence,600)
        runner.space_estimates['build']=128*1024**2
        adapter=adapter_for(project,runner,None,['proofLeft','proofRight'],'kernel')
        adapter.preflight(project);adapter.build(project,{})
        reference,_=adapter.inspect_targets(project,{'Main'},cone=True)
        toolchain=Path(os.environ['LEAN_SYSROOT'])
        header_evidence=evidence
        runner.space_estimates['build']=2_000_000_000
        reader=Path(headers_reader(project,toolchain,header_evidence,runner)['binary'])
        import_index(project,toolchain,reader,header_evidence,runner)
        source_measure(project,header_evidence,runner)
        args=Namespace(project=project,toolchain=toolchain,measurement=header_evidence,
                       out=root/'cone',seconds=600,index_seconds=480,frontier_seconds=120,
                       targets=['proofLeft','proofRight'])
        # The outer native-fixture process already owns the real shared lock.
        with patch('stage1.archive_cone.fcntl.flock'):
            cone_run(args)
        db=sqlite3.connect(args.out/'cone.sqlite3')
        measured={tuple(json.loads(key)):owner for key,owner in db.execute('SELECT id,owner FROM frontier')}
        expected={tuple(r['key']):r['module']for r in reference['owners']}
        self.assertEqual(measured,expected)
        self.assertEqual(measured[('demo','congr_simp')],'Left')
        db.close()

    @unittest.skipUnless(sys.platform=='darwin','requires APFS clonefile')
    def test_apfs_clone_preserves_source_and_refuses_changed_destination(self):
        root=Path(tempfile.mkdtemp(prefix='stage1-433-clone-')).resolve()
        source=root/'input';source.mkdir();(source/'proof').write_bytes(b'baseline proof\x00')
        reference=root/'reference';reference.mkdir();records=root/'records';records.mkdir()
        runner=Mock(external=None,peak=0,minimum_free_bytes=100_000_000_000)
        copy_tree(source,root/'baseline',reference,runner)
        copy_tree(root/'baseline',root/'candidate',records,runner,clone_from=reference)
        self.assertEqual((root/'candidate/proof').read_bytes(),b'baseline proof\x00')
        (root/'candidate/proof').write_bytes(b'edited candidate')
        self.assertEqual((root/'baseline/proof').read_bytes(),b'baseline proof\x00')
        with self.assertRaisesRegex(ValueError,'destination differs'):
            copy_tree(root/'baseline',root/'candidate',records,runner,clone_from=reference)

    def test_module_cut_kernel_gate_and_statement_rejection(self):
        root=Path(tempfile.mkdtemp(prefix='stage1-433-native-')).resolve()
        source=root/'input';source.mkdir()
        (source/'lean-toolchain').write_text(PIN433+'\n')
        (source/'lakefile.toml').write_text('name = "archivefixture"\ndefaultTargets = ["Main"]\n'
            '[[lean_lib]]\nname = "Main"\nroots = ["Main", "Base", "Noise"]\n')
        (source/'Base.lean').write_text('theorem live : True := True.intro\n'
                                      'theorem unused : False → False := fun h => h\n')
        (source/'Main.lean').write_text('import Base\ntheorem target : True := live\n')
        (source/'Noise.lean').write_text('theorem noise : True := True.intro\n')
        out=root/'trim'
        command=[sys.executable,'-B','-m','stage1','trim','--project',str(source),
                 '--out',str(out),'--targets','target','--tier','kernel',
                 '--scope-module','Main','--closure-copy','--isolate-packages',
                 '--fresh-kernel-replay','--max-seconds','300']
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        gate=json.loads((out/'gate.json').read_text())
        self.assertTrue(gate['passed']);self.assertEqual(gate['tier'],'kernel')
        self.assertEqual(gate['exact_statement_diff'],'pass')
        self.assertEqual(gate['statements']['target']['axioms'],[])
        self.assertTrue(all(r['replay']['exit_code']==0 for r in gate['kernel_replay']))
        self.assertFalse((out/'result/Noise.lean').exists())
        self.assertNotIn('unused',(out/'result/Base.lean').read_text())
        candidate=root/'negative-work'
        shutil.copytree((out/'result').resolve(),candidate)
        (candidate/'Main.lean').write_text('import Base\ntheorem target : True ∧ True := ⟨live, live⟩\n')
        evidence=root/'negative';evidence.mkdir();runner=Runner(evidence,180)
        runner.space_estimates['build']=128*1024**2
        adapter=adapter_for(candidate,runner,None,['target'],'kernel')
        adapter.scope_module='Main'
        adapter.fresh_kernel_replay=True
        builds=adapter.build(candidate,{})
        with self.assertRaisesRegex(ValueError,'exact elaborated target statement'):
            adapter.gate(candidate,{}, {'target':'Main'},gate['versions'],baseline=gate,builds=builds)
        (candidate/'Main.lean').write_text('import Base\naxiom trick : True\ntheorem target : True := trick\n')
        builds=adapter.build(candidate,{})
        with self.assertRaisesRegex(ValueError,'forbidden axioms'):
            adapter.gate(candidate,{}, {'target':'Main'},gate['versions'],baseline=gate,builds=builds)


if __name__=='__main__':unittest.main()
