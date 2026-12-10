import unittest
from pathlib import Path
from unittest.mock import patch
from argparse import Namespace
import tempfile

from .archive_modules import (source_info,classify,executable_a,affected,
                              fanouts,import_edits,topological,cut_graph)
from .archive_kernel import ArchiveRunner
from .runtime import BudgetExceeded


class ArchiveModuleFixtures(unittest.TestCase):
    def test_sweep_and_probe_refuse_an_unguarded_destination_before_mkdir(self):
        from .sweep import run as sweep
        from .probe import run as probe
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder)
            for name,run in [('sweep',sweep),('probe',probe)]:
                out=root/name
                args=Namespace(out=out,resume_verified=root/'baseline',accepted_run=root/'previous',
                    reuse_cone_from=root/'cone',classification=root/'classification',inventory_from=root/'inventory',tier='kernel')
                with patch('stage1.__main__.workspace_policy',side_effect=RuntimeError('guard refused')):
                    with self.assertRaisesRegex(RuntimeError,'guard refused'):run(args)
                self.assertFalse(out.exists())

    def test_removed_aggregator_bridge_keeps_its_live_dependency_reachable(self):
        graph={'Main':['Agg'],'Agg':['DeadBridge'],'DeadBridge':['Live'],'Live':[]}
        result,edited,frontiers=cut_graph(graph,{'DeadBridge'},{'Agg','DeadBridge'})
        self.assertEqual(result['Agg'],['Live']);self.assertEqual(edited,{'Agg'})
        after,_=import_edits(b'import DeadBridge\n',{'DeadBridge'},frontiers)
        self.assertEqual(after,b'import Live\n')
        with self.assertRaisesRegex(ValueError,'non-aggregator'):
            cut_graph(graph,{'DeadBridge'},set())

    def test_frontier_splicing_avoids_duplicate_and_implicit_init_imports(self):
        after,_=import_edits(b'import GoneA\nimport GoneB\n',{'GoneA','GoneB'},
            {'GoneA':['Init','Live'],'GoneB':['Init','Live','Other']})
        self.assertEqual(after,b'import Live\nimport Other\n')

    def test_self_memory_work_stops_at_the_soft_limit_before_36_gib(self):
        runner=ArchiveRunner.__new__(ArchiveRunner);runner.utc_deadline=float('inf')
        runner.rss_limit_kib=32*1024**2;runner.interrupted=False
        runner.deadline=runner.phase_deadline=float('inf');runner.peak=0;runner.minimum_free=60_000_000_000
        with patch('stage1.runtime.process_tree_rss',return_value=33*1024**2), \
             patch.object(runner,'free',return_value=200_000_000_000),patch.object(runner,'workspace_check'):
            with self.assertRaisesRegex(BudgetExceeded,'32 GiB'):
                runner.check(Path('/unused'))
        self.assertEqual(runner.peak,33*1024**2)

    def test_direct_a_does_not_authorize_breaking_a_retained_outside_importer(self):
        graph={'Main':['Agg','Bridge'],'Bridge':['B'],'Agg':['Dead'],
               'Dead':['Leaf'],'Leaf':[],'B':['Held'],'Held':[]}
        cone={'Main','Bridge'};pure={'Agg'}
        a,b,users=classify(graph,cone,pure)
        self.assertEqual(a,{'Dead','Leaf','Held'})
        self.assertEqual(b,{'Agg','B'})
        selected,protected,edited=executable_a(graph,a,pure)
        self.assertEqual(selected,{'Dead','Leaf'})
        self.assertEqual(protected,{'Held':'B'})
        self.assertEqual(edited,{'Agg'})
        self.assertEqual(affected(users,edited,selected),{'Agg','Main'})
        self.assertEqual(fanouts(graph,cone,b),{'Agg':(1,1),'B':(2,2)})

    def test_pure_aggregator_exception_does_not_reclassify_a_source_importer(self):
        a,b,_=classify({'Main':['Dead'],'Dead':[]},{'Main'},{'Main'})
        self.assertEqual(a,{'Dead'});self.assertEqual(b,set())
        a,b,_=classify({'Main':['Dead'],'Dead':[]},{'Main'},set())
        self.assertEqual(a,set());self.assertEqual(b,{'Dead'})

    def test_aggregator_requires_only_imports_and_zero_compiled_records(self):
        raw=b'/- comment -/\nimport Base\npublic import Other\n'
        self.assertTrue(source_info(raw,0)['pure_aggregator'])
        self.assertFalse(source_info(raw,1)['pure_aggregator'])
        for extra in [b'attribute [simp] foo\n',b'open Nat\n',b'namespace X\nend X\n']:
            self.assertFalse(source_info(raw+extra,0)['pure_aggregator'])

    def test_source_registration_flags_ignore_comments_and_strings(self):
        raw=b'''-- initialize and instance
def text := "syntax initialize @[simp]"
@[simp] theorem fact : True := True.intro
local instance : Inhabited Nat := inferInstance
syntax "newthing" : term
initialize pure ()
'''
        self.assertEqual(set(source_info(raw,5)['flags']),
                         {'instance','syntax_macro_notation','attribute','simp_set','initialize'})
        self.assertEqual(source_info(b'-- initialize\ndef text := "syntax instance initialize"\n',1)['flags'],[])

    def test_import_line_edits_preserve_unicode_offsets_and_nonimport_bytes(self):
        raw='/- α -/\r\n\r\nimport Gone\r\nimport Keep\r\n'.encode()
        after,edits=import_edits(raw,{'Gone'})
        self.assertEqual(after,'/- α -/\r\n\r\nimport Keep\r\n'.encode())
        self.assertEqual(edits[0]['line'],3)
        self.assertEqual(raw[edits[0]['start']:edits[0]['end']],b'import Gone\r\n')
        with self.assertRaisesRegex(ValueError,'outside a pure aggregator'):
            import_edits(b'import Gone\ntheorem keep : True := True.intro\n',{'Gone'})

    def test_fanout_counts_transitive_users_once_and_rejects_cycles(self):
        graph={'Main':['Left','Right'],'Left':['Base'],'Right':['Base'],'Base':[]}
        self.assertEqual(fanouts(graph,{'Main','Left','Right'},{'Base'})['Base'],(3,3))
        with self.assertRaisesRegex(ValueError,'cycle'):
            topological({'A':['B'],'B':['A']})


if __name__=='__main__':unittest.main()
