"""Public API diagnostic proposals must not become unvalidated source edits."""
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from .aggressive import potential, propose


class AggressiveTests(unittest.TestCase):
    def fixture(self):
        raw=b'@[simp] theorem unused : True := True.intro\n'
        c=dict(id=0,module='M',start=0,end=len(raw),source_sha256=hashlib.sha256(raw).hexdigest(),
               bucket='syntax_attribute_scoped_initialize',records=[0],cone_keys=[],aliases=['M'])
        mapping=dict(commands=[c],records=[dict(command_id=0,in_cone=False,already_removed=False)])
        end=len(raw.rstrip());syntax={0:dict(id=0,parsed=True,nodes=[
            dict(kind='Lean.Parser.Command.declaration',start=0,end=end),
            dict(kind='Lean.Parser.Command.theorem',start=8,end=end)])}
        return mapping,{'M':raw},syntax

    def test_kept_compiled_source_or_unknown_consumer_restores_dependency(self):
        mapping,sources,syntax=self.fixture();kinds=potential(mapping,sources)
        self.assertEqual(propose(mapping,sources,syntax,kinds,[],[])['command_ids'],[0])
        for kind in ['compiled_term','source','unresolved_lexical_reference']:
            edge=dict(consumer=None,producer=0,kind=kind)
            result=propose(mapping,sources,syntax,kinds,[edge],[])
            self.assertEqual(result['command_ids'],[]);self.assertEqual(result['kept_reference_retained'],[0])
        # Ordinary proposals are a hypothetical co-removal set, not accepted edits.
        edge=dict(consumer=1,producer=0)
        self.assertEqual(propose(mapping,sources,syntax,kinds,[edge],[1])['command_ids'],[0])

    def test_exact_single_parsed_declaration_required(self):
        mapping,sources,syntax=self.fixture();kinds=potential(mapping,sources)
        cases=[]
        for mutate in [lambda r:r.update(parsed=False),
                       lambda r:r['nodes'][0].update(start=1),
                       lambda r:r['nodes'].append(copy.deepcopy(r['nodes'][0])),
                       lambda r:r['nodes'][0].update(end=999),
                       lambda r:r['nodes'][1].update(kind='Lean.Parser.Command.definition')]:
            bad=copy.deepcopy(syntax);mutate(bad[0]);cases.append(bad)
        for bad in cases:
            self.assertEqual(propose(mapping,sources,bad,kinds,[],[])['parser_retained'],[0])

    def test_cone_invalid_external_registration_or_partial_family_stays(self):
        mapping,sources,_=self.fixture()
        for key,value in [('cone_keys',[['unused']]),('invalid_metadata',True),
                          ('attribute_reference',True),('deriving',True),('bucket','unmapped')]:
            m=copy.deepcopy(mapping);m['commands'][0][key]=value
            self.assertEqual(potential(m,sources),{})
        for key in ['in_cone','already_removed']:
            m=copy.deepcopy(mapping);m['records'][0][key]=True;self.assertEqual(potential(m,sources),{})
        with self.assertRaisesRegex(ValueError,'authenticated'):potential(mapping,{'M':sources['M']+b' '})

    def test_unknown_wrappers_private_and_attribute_arguments_remain_unknown(self):
        mapping,sources,_=self.fixture()
        for raw in [b'@[simp] private theorem h : True := True.intro',
                    b'set_option maxRecDepth 100 in @[simp] theorem h : True := True.intro',
                    b'@[simp 1000] theorem h : True := True.intro',
                    b'@[irreducible] def d : Nat := 7']:
            c=mapping['commands'][0];c.update(end=len(raw),source_sha256=hashlib.sha256(raw).hexdigest())
            self.assertEqual(potential(mapping,{'M':raw}),{})

    def test_cli_no_unvalidated_trim_fullreport_or_scope_and_resume_flag(self):
        from .v01 import main,Pipeline
        from argparse import Namespace
        for command,flags in [('trim',[]),('report',[]),('report',['--fast','--only','internal'])]:
            with patch('stage1.v01.Pipeline')as pipeline,contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
                main([command,'/unused','--target','t','--out','/unused-out','--aggressive',*flags])
            pipeline.assert_not_called()
        p=object.__new__(Pipeline);p.args=Namespace(command='report',project='fixture',target=['t'],jobs=1,memory_gib=30,max_seconds=60,build_growth_bytes=1,subdir='',toolchain_dir=None,fast=True,stream_threshold=64,aggressive=True);p.out=Path('output')
        self.assertIn('--aggressive',p.resume_command())


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE')=='1'and shutil.which('lake'),'requires native Lean analysis fixture')
class NativeAggressiveReportTests(unittest.TestCase):
    def test_public_api_proposals_keep_actual_compiled_and_source_references(self):
        from .adapter import PIN
        from .runtime import Runner
        root=Path(tempfile.mkdtemp(prefix='stage1-aggressive-report-')).resolve();project=root/'project';project.mkdir();evidence=root/'evidence';evidence.mkdir()
        (project/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (project/'lakefile.toml').write_text('name="Fixture"\ndefaultTargets=["Fixture"]\n[[lean_lib]]\nname="Fixture"\n')
        text='''@[simp] theorem freeSimp (n : Nat) : n + 0 = n := Nat.add_zero n
@[simp] theorem referenced : True := True.intro
@[irreducible] def keptDefinition : True := referenced
@[simp] private theorem privateTagged : True := True.intro
theorem registered : True := True.intro
attribute [simp] registered
class Flag (α : Type) where
  value : Nat
instance freeBool : Flag Bool := ⟨7⟩
instance keptNat : Flag Nat := ⟨8⟩
theorem target : (inferInstance : Flag Nat).value = 8 := rfl
'''
        (project/'Fixture.lean').write_text(text);runner=Runner(evidence,900)
        runner.run('build-aggressive-fixture',['lake','--keep-toolchain','build'],project)
        out=root/'report'
        runner.run('report-aggressive',[sys.executable,'-B','-m','stage1.v01','report',str(project),'--target','target','--out',str(out),'--fast','--aggressive','--max-seconds','600','--jobs','1','--memory-gib','30'],Path(__file__).resolve().parent.parent)
        report=json.loads((out/'report.json').read_text());self.assertIsNone(report['proposal_gate_tier']);self.assertTrue(report['no_project_build_or_gate'])
        rows=report['public_api_proposals'];names=' '.join(n for r in rows for n in r['names'])
        self.assertIn('freeSimp',names)
        # The ordinary plan removes the unused instance, so it isn't an extra.
        for name in ['freeBool','referenced','privateTagged','registered','keptNat']:self.assertNotIn(name,names)
        self.assertTrue(all(r['category']=='public_api_removal'for r in rows))
        plan=json.loads((out.with_name(out.name+'.proof-reducer')/'passes/compiled-plan-01/plan.json').read_text())
        self.assertTrue(set(plan['aggressive_proposals']['command_ids']).isdisjoint(plan['command_ids']))
        self.assertIn(text.encode().index(b'instance freeBool'),{e['start'] for e in plan['edits']})
        self.assertFalse(plan['aggressive_proposals']['cluster_bisection_run']);self.assertFalse(plan['aggressive_proposals']['trim_supported'])
        self.assertEqual((project/'Fixture.lean').read_text(),text)
