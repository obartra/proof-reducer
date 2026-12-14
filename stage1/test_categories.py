"""Category filtering must preserve public callers and authenticate source spans."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch
from .categories import annotate, counts, limit_ids, source_category, validate_selection


class CategoryTests(unittest.TestCase):
    def test_private_modifier_not_helper_spelling_or_comment_is_authority(self):
        cases=[(b'private theorem h : True := by trivial','internal'),
               (b'/- docs -/ noncomputable private def h := 7','internal'),
               (b'theorem publicProof : True := by trivial','public_lemma'),
               (b'def _private_helper := 7','public_definition'),
               (b'-- private\ndef ordinary := "private theorem"','public_definition'),
               (b'@[simp] private theorem h : True := by trivial','unknown'),
               (b'set_option trace.foo true in private def h := 7','unknown'),
               (b'example : True := by trivial','example'),
               (b'#check Nat','scratch')]
        for source,category in cases:
            with self.subTest(source=source):self.assertEqual(source_category(source)[0],category)

    def mapping(self):
        source=b'private def dead := 7\ndef publicCaller := dead\nprivate theorem free : True := by trivial\n'
        starts=[0,source.index(b'def publicCaller'),source.index(b'private theorem')];ends=[starts[1],starts[2],len(source)]
        mapping={'commands':[{'id':i,'module':'M','start':a,'end':b,'source_sha256':hashlib.sha256(source).hexdigest()}for i,(a,b)in enumerate(zip(starts,ends))]}
        return annotate(mapping,{'M':source}),source

    def test_kept_public_caller_restores_private_dependency_and_cycle(self):
        mapping,_=self.mapping();edges=[{'producer':0,'consumer':1}]
        self.assertEqual(limit_ids(mapping,{0,1,2},edges,'internal'),{2})
        # Cross-category SCC stays intact when the public command is retained.
        edges.append({'producer':1,'consumer':0})
        self.assertEqual(limit_ids(mapping,{0,1,2},edges,'internal'),{2})
        self.assertEqual(limit_ids(mapping,{0,1,2},edges,None),{0,1,2})

    def test_source_hash_and_extent_cannot_be_forged(self):
        mapping,source=self.mapping()
        with self.assertRaisesRegex(ValueError,'authenticated'):annotate(mapping,{'M':source+b'\n'})
        mapping['commands'][0]['end']=len(source)+1
        with self.assertRaisesRegex(ValueError,'extent'):annotate(mapping,{'M':source})

    def test_no_whole_module_or_public_co_removal(self):
        mapping,_=self.mapping();validate_selection(mapping,{0,2},'internal')
        with self.assertRaisesRegex(ValueError,'whole-module'):validate_selection(mapping,{0},'internal',[object()])
        with self.assertRaisesRegex(ValueError,'non-private'):validate_selection(mapping,{0,1},'internal')
        with self.assertRaisesRegex(ValueError,'unsupported'):limit_ids(mapping,{0},[],'public')
        self.assertEqual(counts(mapping,{0,2})['internal'],2)
        self.assertEqual(counts(mapping)['public_definition'],1)

    def test_cli_internal_scope_selects_merged_and_rejects_slow(self):
        from .v01 import main
        with patch('stage1.v01.Pipeline')as pipeline:
            self.assertEqual(main(['report','fixture','--target','t','--out','fixture-report','--only','internal']),0)
            args=pipeline.call_args.args[0];self.assertTrue(args.merged);self.assertEqual(args.only,'internal')
        with patch('sys.stderr'):
            with self.assertRaises(SystemExit):main(['report','fixture','--target','t','--only','internal','--slow'])

    def test_resume_command_preserves_scope(self):
        from argparse import Namespace
        from .v01 import Pipeline
        pipeline=object.__new__(Pipeline);pipeline.args=Namespace(command='trim',project='fixture',target=['t'],jobs=1,memory_gib=30,max_seconds=60,build_growth_bytes=1,only='internal',subdir='',toolchain_dir=None,merged=True,stream_threshold=64);pipeline.out=Path('output')
        self.assertIn('--only internal',pipeline.resume_command())

# Analysis-only integration: this does not rerun or certify the blocked A6 gate.
import os,shutil,tempfile,sys,json
@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE')=='1'and shutil.which('lake'),'requires native Lean analysis fixture')
class NativeCategoryReportTests(unittest.TestCase):
    def test_internal_report_retains_public_callers_and_their_private_dependencies(self):
        from .adapter import PIN
        from .runtime import Runner
        root=Path(tempfile.mkdtemp(prefix='stage1-category-report-')).resolve();project=root/'project';project.mkdir();evidence=root/'evidence';evidence.mkdir()
        (project/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (project/'lakefile.toml').write_text('name="Fixture"\ndefaultTargets=["Fixture"]\n[[lean_lib]]\nname="Fixture"\n')
        text='private def called : Nat := 7\ndef publicCaller : Nat := called\nprivate def free : Nat := 8\ntheorem target : True := True.intro\n'
        (project/'Fixture.lean').write_text(text);runner=Runner(evidence,900)
        runner.run('build-category-fixture',['lake','--keep-toolchain','build'],project)
        out=root/'report'
        runner.run('report-internal',[sys.executable,'-B','-m','stage1.v01','report',str(project),'--target','target','--out',str(out),'--fast','--only','internal','--max-seconds','600','--jobs','1','--memory-gib','30'],Path(__file__).resolve().parent.parent)
        report=json.loads((out/'report.json').read_text());self.assertEqual(report['only'],'internal');self.assertIsNone(report['proposal_gate_tier']);self.assertTrue(report['no_project_build_or_gate'])
        rows=report['removable_declarations'];self.assertEqual(len(rows),1);self.assertEqual(rows[0]['category'],'internal');self.assertIn('free',' '.join(rows[0]['names']));self.assertNotIn('called',' '.join(rows[0]['names']))
        plan=json.loads((out.with_name(out.name+'.proof-reducer')/'passes/compiled-plan-01/plan.json').read_text());self.assertEqual(plan['module_edits'],[])
        self.assertEqual((project/'Fixture.lean').read_text(),text)
