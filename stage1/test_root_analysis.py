"""Root-only planning boundary and authentic compiled-data controls."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import contextlib
import io

from .adapter import needed_paths
from .root_analysis import CompiledRootData, import_order


def declaration(name, edges=(), *, kind='theorem', type_hash=1):
    return dict(key=name if isinstance(name, list) else name.split('.'),
                name='.'.join(map(str, name)) if isinstance(name, list) else name,
                theorem=kind=='theorem', kind=kind, typeHash=type_hash,
                edges=[e if isinstance(e, list) else e.split('.') for e in edges])


def module(name, records=(), imports=(), *, root=True, total=None):
    return dict(module=name, records=list(records), imports=list(imports), root=root,
                total=len(records) if total is None else total)


class RootAnalysisTests(unittest.TestCase):
    def test_fast_report_default_and_explicit_collector_choice(self):
        from .v01 import main
        for flags,expected in [([],True),(['--root-analysis'],True),(['--no-root-analysis'],False),
                               (['--analysis-batch-commit'],False)]:
            with self.subTest(flags=flags), patch('stage1.v01.Pipeline') as pipeline:
                pipeline.return_value.run.return_value={}
                with contextlib.redirect_stdout(io.StringIO()):
                    main(['report',str(Path(__file__).parent),'--fast','--target','target',*flags])
                self.assertEqual(pipeline.call_args.args[0].root_analysis,expected)

    def test_flag_rejects_gate_and_batch_contexts_before_pipeline(self):
        from .v01 import main
        for argv in [['trim'], ['report'], ['report','--fast','--analysis-batch-commit']]:
            with self.subTest(argv=argv), patch('stage1.v01.Pipeline') as pipeline:
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    main([*argv,'/unused-input','--target','target','--root-analysis'])
                pipeline.assert_not_called()

    def test_root_closure_and_family_edges_keep_external_frontier(self):
        rows=[module('R',[declaration('target',['data.rec']), declaration('data.rec',['data']),
                          declaration('data',['Nat']), declaration('unused')],['Init']),
              module('Init',[declaration('Nat',kind='other')],root=False,total=1000)]
        data=CompiledRootData(rows,['R'])
        self.assertEqual({tuple(k) for k in data.cone(['R'],['target'])['cone']},
                         {('target',),('data','rec'),('data',),('Nat',)})
        self.assertEqual(data.index()[0]['declarations'][-1]['canonical_module'],'R')

    def test_duplicate_root_proof_uses_first_owner_and_last_proof_edges(self):
        rows=[module('A',[declaration(['private',7],['old']),declaration('old')]),
              module('B',[declaration(['private',7],['new']),declaration('new'),
                          declaration('target',[['private',7]])],['A'])]
        data=CompiledRootData(rows,['A','B']);reach=data.cone(['B'],['target'])
        self.assertEqual({tuple(k) for k in reach['cone']},{('target',),('private',7),('new',)})
        self.assertEqual(next(r['module'] for r in reach['owners'] if r['key']==['private',7]),'A')

    def test_dependency_root_overlap_or_back_import_is_unsupported(self):
        data = CompiledRootData([module('R',[declaration('x')],['D']),
                                 module('D',[declaration('x')],root=False)],['R'])
        with self.assertRaisesRegex(ValueError,'requires a compiled cone certificate'):
            data.cone(['R'], ['x'])
        with self.assertRaisesRegex(ValueError,'import cycle'):
            CompiledRootData([module('R',[],['D']),module('D',[],['R'],root=False)],['R'])
        with self.assertRaisesRegex(ValueError,'imports root package'):
            CompiledRootData([module('R',[],['D']),module('A'),
                              module('D',[],['A'],root=False)],['R','A'])

    def test_shared_foreign_proof_requires_exact_context_and_owner_certificate(self):
        rows = [module('R',[declaration('x')],['D']),
                module('D',[declaration('x')],root=False)]
        cert = dict(roots=['R'], targets=['x'], root_cone=[['x']],
                    owners=[dict(key=['x'],module='D')])
        data = CompiledRootData(rows,['R'],cert)
        self.assertEqual(data.cone(['R'],['x'])['owners'],cert['owners'])
        with self.assertRaisesRegex(ValueError,'context differs'):
            data.cone(['R'],['other'])
        for bad in [dict(cert,owners=[]),
                    dict(cert,owners=[dict(key=['x'],module='R')]),
                    dict(cert,root_cone=[['absent']])]:
            with self.assertRaises(ValueError):
                CompiledRootData(rows,['R'],bad).cone(['R'],['x'])

    def test_incomplete_or_ambiguous_metadata_fails_closed(self):
        for rows in [[module('R',[declaration('x')],total=2)],
                     [module('R',[declaration('x',['absent'])])],
                     [module('R'),module('R')],
                     [module('R',[],['Missing'])],
                     [module('R'),module('Unreachable',root=False)]]:
            with self.assertRaises(ValueError):CompiledRootData(rows,['R'])
        with self.assertRaisesRegex(ValueError,'ambiguous compiled declaration'):
            CompiledRootData([module('A',[declaration('x')]),
                              module('B',[declaration('x',type_hash=2)],['A'])],['A','B'])

    def test_needed_files_are_read_once(self):
        # Once, a large project spent 39 minutes reading the same imports again for each of its files.
        with tempfile.TemporaryDirectory() as tmp:
            paths={}
            for i in range(60):
                paths[f'M{i}']=Path(tmp,f'M{i}.lean')
                paths[f'M{i}'].write_text(f'import M{i-1}\n' if 0<i<40 else '')
            read=[];original=Path.read_text
            with patch.object(Path,'read_text',lambda p,*a,**k:(read.append(p),original(p,*a,**k))[1]):
                needed=needed_paths({'M39','M50'},paths)
        self.assertEqual(set(needed),{*(f'M{i}' for i in range(40)),'M50'})
        self.assertEqual(len(read),41)

    def test_cone_import_context_cannot_resolve_unreachable_root(self):
        data=CompiledRootData([module('A',[declaration('target',['x'])]),
                               module('B',[declaration('x')])],['A','B'])
        with self.assertRaisesRegex(ValueError,'missing from the index'):
            data.cone(['A'],['target'])
        self.assertEqual(import_order({'A':[],'B':['A']},['B']),{'A':0,'B':1})


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE')=='1','native compiled data control')
class NativeRootAnalysisTests(unittest.TestCase):
    def test_direct_root_index_and_root_cone_equal_imported_reference(self):
        from .adapter import PIN, adapter_for
        from .runtime import Runner, manifest
        from .root_analysis import collect
        home=Path(tempfile.mkdtemp(prefix='root-analysis-native-'))
        source=home/'input';source.mkdir();(source/'Fixture').mkdir()
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (source/'lakefile.toml').write_text('name="Fixture"\ndefaultTargets=["Fixture"]\n[[lean_lib]]\nname="Fixture"\nglobs=["Fixture.*"]\n')
        (source/'Fixture/Defs.lean').write_text(
            'namespace RootFixture\nprivate def ident (n : Nat) := n\n'
            'def needed : Nat → Nat | 0 => ident 0 | n+1 => needed n + 1\n'
            'inductive Box where | box : Nat → Box\n'
            'def unused : Nat := 37\n'
            'scoped notation "fixtureZero" => (0 : Nat)\nend RootFixture\n')
        (source/'Fixture.lean').write_text('import Fixture.Defs\n'
            'open scoped RootFixture\n'
            'theorem target : RootFixture.needed 0 = 0 := rfl\n'
            'theorem unusedScoped : fixtureZero = 0 := rfl\n')
        evidence=home/'evidence';evidence.mkdir()
        runner=Runner(evidence,1800);adapter=adapter_for(source,runner,None,['target'],'kernel')
        adapter.run(source,'fixture-update','update')
        adapter.run(source,'fixture-build','build')
        before=manifest(source)
        paths=adapter.discover(source)[1]
        old_index=adapter.index(source,paths)
        old_cone,_=adapter.inspect_targets(source,sorted(paths),cone=True)
        out=home/'analysis';out.mkdir();data=collect(adapter,source,paths,out)
        self.assertEqual(data.index(),old_index)
        root_keys={tuple(d['key']) for m in old_index for d in m['declarations']}
        new=data.cone(sorted(paths),['target'])
        self.assertEqual(root_keys.intersection(map(tuple,new['cone'])),
                         root_keys.intersection(map(tuple,old_cone['cone'])))
        self.assertEqual(before,manifest(source))
        receipt=json.loads((out/'root-analysis-receipt.json').read_text())
        self.assertFalse(receipt['environment_imported'])
        self.assertFalse(receipt['dependency_bodies_indexed'])
        self.assertTrue(receipt['dependency_bodies_walked_for_exact_cone'])
        self.assertGreater(receipt['dependency_modules'],0)
        self.assertLess(receipt['dependency_records'],200)
        # Full planning equality includes the authentic imported scoped parser,
        # metadata, source references and root compiled edges, not just counts.
        import sys, gzip
        reports=[]
        for label,flags in [('ordinary',['--no-root-analysis']),('root-only',['--root-analysis'])]:
            output=home/label
            runner.run('fixture-'+label,[sys.executable,'-B','-m','stage1.v01','report',str(source),
                '--out',str(output),'--target','target','--fast','--jobs','1',
                '--memory-gib','8','--max-seconds','600',*flags],Path(__file__).resolve().parent.parent)
            ck=json.loads((output.with_name(output.name+'.proof-reducer')/'checkpoint.json').read_text())
            reports.append(Path(ck['passes']['compiled-plan']['path']))
            value=json.loads((output/'report.json').read_text())
            self.assertTrue(value['no_project_build_or_gate'])
            self.assertIsNone(value['proposal_gate_tier'])
        for name in ['mapping','references','compiled-edges','index']:
            values=[]
            for folder in reports:
                with gzip.open(folder/(name+'.json.gz'),'rt') as handle:values.append(json.load(handle))
            self.assertEqual(*values,name)
        plans=[json.loads((folder/'plan.json').read_text()) for folder in reports]
        for field in ['edits','command_ids','module_edits','closure','category_counts']:
            self.assertEqual(plans[0][field],plans[1][field],field)
        self.assertEqual(before,manifest(source))


if __name__=='__main__':unittest.main()
