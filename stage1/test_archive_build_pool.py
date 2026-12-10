import unittest
from .archive_build_pool import ready_modules

class BuildPoolFixtures(unittest.TestCase):
    def test_dependency_wave_and_running_outputs_are_not_committed(self):
        graph={'A':[],'B':[],'C':['A','B'],'D':['C']};order=list(graph)
        self.assertEqual(ready_modules(order,graph,{},{}),['A','B'])
        self.assertEqual(ready_modules(order,graph,{'A':1},{'B':1}),[])
        self.assertEqual(ready_modules(order,graph,{'A':1,'B':1},{}),['C'])
    def test_unchanged_dependencies_are_available(self):
        self.assertEqual(ready_modules(['A'],{'A':['Unchanged']},{},{}),['A'])

    def test_pool_commits_canary_only_and_preserves_relative_logs(self):
        import json,tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from .archive_build_pool import run
        from .runtime import atomic
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);records=root/'records';records.mkdir();control=root/'control.json'
            atomic(control,dict(workers=3,memory_bytes=100*1024**3))
            names=[f'M{i:03}'for i in range(100)];plan=dict(topological_rebuild=names,rebuild_modules=names,rewritten_imports={m:[]for m in names})
            parent=SimpleNamespace(interrupted=False,peak=0,check=lambda p:None)
            def build(project,toolchain,evidence,one,runner,seconds):
                module=one['topological_rebuild'][0];(evidence/'build.log').write_text(module)
                return dict(modules={module:dict(receipt=dict(log='build.log',wall_seconds=1),outputs={})})
            state={}
            with patch('stage1.archive_build_pool.build',build):run(root,root,records,plan,parent,dict(build_control=str(control),context_counts={m:1 for m in names}),state)
            progress=json.loads((records/'build-progress.json').read_text());self.assertEqual(set(progress['modules']),set(names[:2]))
            self.assertEqual(state['build_attempts'],[True,True]);self.assertTrue(json.loads((records/'canary-result.json').read_text())['passed'])
            for row in progress['modules'].values():self.assertTrue((records/row['receipt']['log']).is_file())

    def test_historical_compiler_reserve_does_not_lower_memory_watchdog(self):
        from .archive_scheduler import build_reserve,GIB
        cfg=dict(context_counts={'M':186200},module_build_reserves={'M':20*GIB})
        self.assertEqual(build_reserve(cfg,'M'),20*GIB)
        self.assertEqual(build_reserve(dict(context_counts=cfg['context_counts']),'M'),26.5*GIB)
        with self.assertRaises(ValueError):build_reserve(dict(cfg,module_build_reserves={'M':1}),'M')
