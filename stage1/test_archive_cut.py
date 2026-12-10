import json
import os
import sqlite3
import subprocess
import signal
import time
from pathlib import Path
import tempfile
import unittest

from .archive_cut import minimal_setup, build, source_check, valid_replay, audit_helper, audit
from .adapter import adapter_for, PIN433
from .archive_kernel import ArchiveRunner, script, STOCK_SHA, BEGIN, OK
from .runtime import sha


class ArchiveCutFixtures(unittest.TestCase):
    def test_minimal_setup_preserves_package_options_and_library_override(self):
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder)
            (root/'lakefile.toml').write_text('''name = "tree"
[leanOptions]
autoImplicit = false
maxHeartbeats = 4000000
[[lean_lib]]
name = "Fields"
globs = ["GroundTheory.LocalFields.+"]
leanOptions = {synthInstance.maxHeartbeats = 400000}
''')
            setup=minimal_setup(root,'GroundTheory.LocalFields.Example')
            self.assertEqual(setup['options'],{'autoImplicit':False,'maxHeartbeats':4000000,'synthInstance.maxHeartbeats':400000})
            self.assertEqual(setup['package'],'tree');self.assertEqual(setup['importArts'],{})
            self.assertNotIn('synthInstance.maxHeartbeats',minimal_setup(root,'Main')['options'])

    def test_exact_source_plan_and_unplanned_statement_change(self):
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);project=root/'project';(project/'src').mkdir(parents=True)
            evidence=root/'evidence';(evidence/'copy').mkdir(parents=True)
            sources={'src/Main.lean':'import Agg\ntheorem target : True := True.intro\n',
                     'src/Agg.lean':'import Gone\n','src/Gone.lean':'theorem gone : True := True.intro\n',
                     'lean-toolchain':PIN433+'\n'}
            db=sqlite3.connect(evidence/'copy/copy.sqlite3');db.execute('CREATE TABLE files(path TEXT,sha TEXT)')
            for rel,text in sources.items():
                p=project/rel;p.write_text(text);db.execute('INSERT INTO files VALUES (?,?)',(rel,sha(p)))
            db.commit();db.close();(project/'src/Gone.lean').unlink();(project/'src/Agg.lean').write_text('')
            plan={'removed_modules':['Gone'],'edits':{'Agg':{'after_sha256':sha(project/'src/Agg.lean')}}}
            class Checked:
                def check(self,path):pass
            self.assertTrue(source_check(project,evidence,plan,Checked())['passed'])
            (project/'src/Main.lean').write_text('theorem target : False := by sorry\n')
            with self.assertRaisesRegex(ValueError,'unplanned candidate'):
                source_check(project,evidence,plan,Checked())
            result=json.loads((evidence/'source-edit-audit.json').read_text())
            self.assertEqual(result['unplanned_changes'],['src/Main.lean'])
            self.assertFalse(result['full_gate_passed'])

    def test_receipt_requires_pinned_stock_script_and_untampered_output(self):
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);source=root/'replay.lean';output=root/'replay.stdout';receipt=root/'replay.json'
            source.write_text(script(['Live'],marker_output=output));output.write_text(BEGIN+'Live\n'+OK+'Live\n')
            record=dict(stock_checker_source_sha256=STOCK_SHA,checked=['Live'],module_sha256={'Live':'compiled-hash'},
                        source=str(source),output=str(output),source_sha256=sha(source),output_sha256=sha(output))
            receipt.write_text(json.dumps(record));self.assertTrue(valid_replay(receipt,'Live','compiled-hash'))
            source.write_text(script(['Live'],marker_output=output));record['source_sha256']=sha(source);receipt.write_text(json.dumps(record))
            self.assertTrue(valid_replay(receipt,'Live','compiled-hash'))
            self.assertFalse(valid_replay(receipt,'Live','other-compiled-hash'))
            # Even a self-consistent recorded hash cannot substitute a script
            # that only prints successful markers for the pinned checker call.
            source.write_text('import Lean\n#eval IO.println "pretend success"\n');record['source_sha256']=sha(source)
            receipt.write_text(json.dumps(record));self.assertFalse(valid_replay(receipt,'Live','compiled-hash'))
            source.write_text(script(['Live'],marker_output=output));record['source_sha256']=sha(source);receipt.write_text(json.dumps(record))
            output.write_text(BEGIN+'Live\n');self.assertFalse(valid_replay(receipt,'Live','compiled-hash'))

    def test_archive_audit_memory_policy_preserves_every_other_source_byte(self):
        with tempfile.TemporaryDirectory()as folder:
            evidence=Path(folder)
            class Checked:
                def admit(self,*args,**kwargs):pass
            helper,digest=audit_helper(evidence,Checked())
            original=Path(__file__).with_name('Native.lean').read_text()
            self.assertEqual(helper.read_text().replace('(leakEnv := true) ',''),original)
            self.assertEqual(sha(helper),digest)
            self.assertEqual(audit_helper(evidence,Checked()),(helper,digest))


@unittest.skipUnless(os.getenv('STAGE1_TEST_ARCHIVE_NATIVE')=='1','requires pinned 4.33.1')
class ArchiveCutNativeFixtures(unittest.TestCase):
    def test_minimal_setup_matches_stock_and_bypassed_bridge_passes_the_gate(self):
        root=Path(tempfile.mkdtemp(prefix='stage1-433-module-cut-')).resolve();project=root/'project';(project/'src').mkdir(parents=True)
        (project/'lean-toolchain').write_text(PIN433+'\n')
        (project/'lakefile.toml').write_text('''name = "tree"
srcDir = "src"
defaultTargets = ["Main"]
moreLeanArgs = ["--tstack=400000"]
[leanOptions]
autoImplicit = false
relaxedAutoImplicit = false
maxHeartbeats = 4000000
[[lean_lib]]
name = "Main"
roots = ["Main", "Agg", "Bridge", "Live", "Gone"]
''')
        sources={'Main':'import Agg\ntheorem target : True := live\n',
            'Agg':'import Bridge\n','Bridge':'import Live\nimport Gone\n',
            'Live':'theorem live : True := True.intro\n','Gone':'theorem unused : False → False := fun h => h\n'}
        for m,text in sources.items():(project/'src'/f'{m}.lean').write_text(text)
        evidence=root/'evidence';evidence.mkdir();runner=ArchiveRunner(evidence,600);runner.rss_limit_kib=32*1024**2
        runner.space_estimates['build']=128*1024**2;toolchain=Path(os.environ['LEAN_SYSROOT'])
        adapter=adapter_for(project,runner,None,['target'],'kernel');adapter.scope_module='Main';adapter.fresh_kernel_replay=True
        versions=adapter.preflight(project);builds=adapter.build(project,{})
        baseline=adapter.gate(project,{}, {'target':'Main'},versions,builds=builds)
        stock=sha(project/'.lake/build/lib/lean/Live.olean')
        e=root/'direct-rebuild';e.mkdir();r=ArchiveRunner(e,180)
        result=build(project,toolchain,e,{'topological_rebuild':['Live'],'rebuild_modules':['Live']},r)
        self.assertTrue(result['complete'])
        self.assertEqual(sha(project/'.lake/build/lib/lean/Live.olean'),stock)
        # These are disposable candidate inputs, not retained archive baselines.
        (project/'src/Agg.lean').write_text('import Live\n')
        for m in ['Bridge','Gone']:
            (project/'src'/f'{m}.lean').unlink()
            for ext in ['olean','ilean']:(project/'.lake/build/lib/lean'/f'{m}.{ext}').unlink()
        e=root/'cut-rebuild';e.mkdir();r=ArchiveRunner(e,180)
        result=build(project,toolchain,e,{'topological_rebuild':['Agg','Main'],'rebuild_modules':['Agg','Main']},r)
        gate=adapter.gate(project,{}, {'target':'Main'},versions,baseline=baseline,builds=[v['receipt']for v in result['modules'].values()])
        self.assertTrue(gate['passed']);self.assertEqual(gate['exact_statement_diff'],'pass')
        self.assertEqual(gate['statements']['target']['axioms'],[])
        e=root/'process-lifetime-audit';e.mkdir();r=ArchiveRunner(e,180)
        checked=audit(project,project,toolchain,e,r,targets=['target'])
        self.assertEqual(checked['results']['candidate']['targets']['target'],gate['statements']['target'])
        self.assertEqual(checked['import_memory_policy'],'process lifetime')
        # The memory setting cannot turn off the stock axiom audit.
        (project/'src/Main.lean').write_text('import Agg\naxiom prohibited : True\ntheorem target : True := prohibited\n')
        e=root/'bad-audit-build';e.mkdir();r=ArchiveRunner(e,180)
        build(project,toolchain,e,{'topological_rebuild':['Main'],'rebuild_modules':['Main']},r)
        e=root/'bad-process-lifetime-audit';e.mkdir();r=ArchiveRunner(e,180)
        with self.assertRaisesRegex(ValueError,'forbidden axiom'):
            audit(project,project,toolchain,e,r,targets=['target'])


    def test_completed_kernel_marker_survives_interrupted_process(self):
        root=Path(tempfile.mkdtemp(prefix='stage1-433-flushed-markers-')).resolve();project=root/'project'
        (project/'src').mkdir(parents=True);(project/'lean-toolchain').write_text(PIN433+'\n')
        source=project/'src/Tiny.lean';source.write_text('theorem good : True := True.intro\n')
        artifacts=project/'.lake/build/lib/lean';artifacts.mkdir(parents=True)
        evidence=root/'evidence';evidence.mkdir();runner=ArchiveRunner(evidence,180)
        toolchain=Path(os.environ['LEAN_SYSROOT'])
        from .archive_cut import configure, require_pin
        from .archive_kernel import completed
        configure(project,toolchain);require_pin(project,toolchain,runner)
        self.assertEqual(sha(toolchain/'src/lean/LeanChecker.lean'),STOCK_SHA)
        runner.run('compile-marker-fixture',[str(toolchain/'bin/lean'),'--root=src','-o',str(artifacts/'Tiny.olean'),'src/Tiny.lean'],project)
        output=evidence/'check.markers';check=evidence/'check.lean';check.write_text(script(['Tiny'],marker_output=output)+'  IO.sleep 20000\n')
        stdout=evidence/'stdout';process=None
        try:
            with stdout.open('wb')as stream:
                process=subprocess.Popen([str(toolchain/'bin/lean'),str(check)],cwd=project,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
                deadline=time.monotonic()+60
                while time.monotonic()<deadline and process.poll()is None:
                    runner.check(project)
                    if output.exists()and OK+'Tiny' in output.read_text():break
                    time.sleep(.1)
                self.assertIsNone(process.poll(),'fixture must still be sleeping after successful replay')
                self.assertEqual(completed(output.read_text(),['Tiny']),(['Tiny'],None))
                os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=15)
            self.assertEqual(completed(output.read_text(),['Tiny']),(['Tiny'],None))
            (evidence/'controlled-stop.json').write_text(json.dumps(dict(reason='Native fixture stops only after flushed stock replay completion',exit_code=process.returncode,output_sha256=sha(output),source_sha256=sha(check)),indent=2)+'\n')
        finally:
            if process is not None and process.poll()is None:
                os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=15)


if __name__=='__main__':unittest.main()
