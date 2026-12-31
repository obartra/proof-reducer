"""Packaging invariants plus the end-to-end native entry-point fixture."""
import json
from contextlib import nullcontext
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from .v01 import compiler_pin, defaults, Pipeline, configure_output, target_candidates, measured_rows, validate_local_dependencies, external_environment
from .adapter import PIN433RC2, adapter_for, Lean433RC2
from .shared_replay import V01

class PackagingTests(unittest.TestCase):
    def test_the_originals_check_says_when_it_ends(self):
        from .v01 import Pipeline
        pipeline=Pipeline.__new__(Pipeline)
        self.assertFalse(pipeline.original_running)
        seen=[]
        run=pipeline.while_running(lambda:seen.append(pipeline.original_running))
        self.assertTrue(pipeline.original_running)
        run()
        self.assertEqual((seen,pipeline.original_running),([True],False))
        def fail():raise ValueError('rejected')
        with self.assertRaisesRegex(ValueError,'rejected'):pipeline.while_running(fail)()
        self.assertFalse(pipeline.original_running)

    def test_profile_defaults_and_flags(self):
        from .v01 import main
        for command, flags, expected in [
            ('report', [], 'extract'), ('trim', [], 'extract'),
            ('trim', ['--emit-patches','series'], 'cleanup'),
            ('report', ['--profile','cleanup','--include','A'], 'cleanup'),
            ('trim', ['--emit-patches','series','--profile','extract'], 'extract'),
        ]:
            with patch('stage1.v01.Pipeline') as pipeline:
                main([command,'project','--out','out','--target','Demo','--profile',*flags])
                args=pipeline.call_args.args[0]
                self.assertEqual(args.selection,expected)
                self.assertTrue(args.profile)

    def test_baseline_limit_can_exceed_six_hours(self):
        from .v01 import main
        with patch('stage1.v01.Pipeline') as pipeline:
            main(['trim','project','--out','out','--target','Demo','--max-seconds','90000','--baseline-seconds','80000'])
            self.assertEqual(pipeline.call_args.args[0].baseline_seconds,80000)
            with self.assertRaises(SystemExit),patch('sys.stderr'):
                main(['trim','project','--out','out','--target','Demo','--baseline-seconds','0'])
        for left,expected in [(80000,(80000,27000)),(900,(900,900))]:
            pipeline=object.__new__(Pipeline)
            pipeline.runner=type('R',(),dict(deadline=__import__('time').monotonic()+left+.5))()
            self.assertEqual((pipeline.overall_remaining(),pipeline.remaining()),expected)

    def test_keep_file_union(self):
        from .profiles import project_keep
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'.proof-reducer-keep').write_text('# preserved\n_root_.A.x\nB.y\n')
            self.assertEqual(project_keep(root,['B.y','C.z']),['A.x','B.y','C.z'])

    def test_cleanup_decisions(self):
        from .profiles import select
        commands=[dict(id=i,anchors=[f'N{i}.fresh{i+11}'],module='A',path='A.lean',start=i,end=i+1)
                  for i in range(20)]
        commands.append(dict(id=20,anchors=['B.extra'],module='B',path='B.lean',start=0,end=1))
        mapping=dict(commands=commands)
        ids={0,1,20}
        edges=[dict(consumer=20,producer=0)]
        self.assertEqual(select(mapping,ids,edges,'extract')[0],ids)
        self.assertEqual(select(mapping,ids,edges,'cleanup')[0],{1})
        for item in ('B.extra','B'):
            self.assertEqual(select(mapping,ids,edges,'cleanup',[item])[0],ids)
        # Includes never override the filtered eligibility set.
        self.assertEqual(select(mapping,{1},edges,'cleanup',['B'])[0],{1})
        with self.assertRaises(ValueError):
            select(mapping,ids,edges,'cleanup',['Missing'])
        commands.pop(19)
        self.assertFalse(select(mapping,ids,edges,'cleanup')[0])

    def test_cleanup_statement_and_documentation_exclusions(self):
        from .profiles import select
        patterns = ['lemma_2_{}','theorem_5_{}_proof','T{}','AB_{}','PROP{}',
                    'claim{}','def{}','cor{}','thm{}','lem{}','proposition{}',
                    'definition{}','corollary{}','theorem{}','auto_{}','fresh_{}']
        commands=[]
        for pattern in patterns:
            for i in range(20):
                module='Demo.Reuse' if pattern=='fresh_{}' else 'Demo.Core'
                commands.append(dict(id=len(commands), anchors=['N.'+pattern.format(i+1)],
                                     module=module,path='D.lean',start=i,end=i+1))
        commands[2]['anchors']=['N.lemma_2_3']
        commands[40]['anchors']=['N.T48']
        ids=set(range(len(commands)))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'README.md').write_text('Keep N.auto_1 and \x60Reuse\x60.')
            docs=(root,['README.md'],['Demo.Reuse','Demo.Core'])
            def run(profile,include=()):
                return select(dict(commands=commands),ids,[dict(consumer=280,producer=281)],
                              profile,include,documentation=docs)
            selected,rows=run('cleanup')
            self.assertEqual(selected,set(range(282,300)))
            for i in (2,20,40,280,300):
                self.assertEqual(rows[i]['reason'],"maintainer's choice")
            self.assertEqual(rows[281]['reason'],'required by a retained command')
            self.assertEqual(run('extract')[0],ids)
            self.assertEqual(run('cleanup',['N.auto_1'])[0],set(range(280,300)))

    def test_statement_word_inside_a_numbered_name_is_kept(self):
        from .profiles import select, review_name
        def selected(pattern):
            commands=[dict(id=i,anchors=['N.'+pattern.format(i)],module='Demo',path='D.lean',
                           start=i,end=i+1) for i in range(20)]
            return len(select(dict(commands=commands),set(range(20)),[],'cleanup')[0])
        for pattern in ('Theorem{}Statement','gm3_theorem_2_{}','lemma_2_1_claim_{}',
                        'theorem_5_{}_proof','XLemma{}','lemmaproof{}'):
            with self.subTest(pattern=pattern):self.assertEqual(selected(pattern),0)
        for pattern in ('nb050_fresh_{}','nb050_compact_fv_empty_{}','nb3AlphaDummy{}',
                        'dilemma_{}','default_{}'):
            with self.subTest(pattern=pattern):self.assertEqual(selected(pattern),20)
        # Only the last component is a statement name.
        self.assertIsNone(review_name('Theorem.fresh_1'))

    def test_cleanup_does_not_opt_in_siblings(self):
        from .profiles import select
        mapping=dict(commands=[dict(id=1, anchors=['A.x','A.y'], module='A',
                                    path='A.lean', start=0, end=2)])
        self.assertEqual(select(mapping,{1},[],'cleanup',['A.x'])[0],set())
        self.assertEqual(select(mapping,{1},[],'cleanup',['A.x','A.y'])[0],{1})

    def test_reusable_infrastructure(self):
        from .profiles import mentions
        paragraph = """Four general proof layers have no external declaration callers in the current
endpoint. They are retained as reusable infrastructure: `NFStandard.StratificationNormalize`
normalizes arbitrary finite integer type assignments, `NFCompactLeafGate` establishes
compact axiom validity in arbitrary models of the literal finite theory, and
`PartialTotalizationBridgeDev002` proves compatibility of partial and total lowering.
`FocusedFVPaths` supplies generic free-variable embeddings through binding and complement.
The partial/total lowering layer is exposed as `NFChoice.DirectNominalPrf.Nominal.Totalization`.
The focused-variable lemmas are exposed as `NFChoice.DefinitionLeaves.AlphaFocusedFV`.
"""
        modules=['LeanPool.NFStandard.StratificationNormalize','LeanPool.NFCompactLeafGate',
                 'LeanPool.FocusedFVPaths','A.Shared','Demo.Unrelated']
        rows=[dict(names=['Demo.iff','Demo.lower'],module=m) for m in modules]
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'A.lean').write_text('/-! '+paragraph+' iff lower `Shared` -/')
            mentions(root,['A.lean'],rows,modules+['B.Shared'])
            self.assertEqual([[m['match'] for m in row['mentions']] for row in rows],
                             [['NFStandard.StratificationNormalize'],['NFCompactLeafGate'],
                              ['FocusedFVPaths'],[],[]])

    def test_mentions_only_label_candidates(self):
        from .profiles import mentions
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'docs').mkdir()
            (root/'README.md').write_text('Use A.x.\n')
            (root/'docs/guide.md').write_text('see Demo.Part\n')
            (root/'A.lean').write_text('def s := "/-! hidden -/"\n/-! See `y` here. -/\n')
            rows=[dict(names=['A.x','A.y','hidden'],module='Demo.Part',selected=True)]
            mentions(root,['README.md','docs/guide.md','A.lean'],rows)
            self.assertEqual({m['match'] for m in rows[0]['mentions']},{'A.x','y','Demo.Part'})
            self.assertEqual(rows[0]['mentions'][0]['quote'],'see Demo.Part')
            self.assertTrue(rows[0]['selected'])


    def test_patch_revalidation_uses_the_inventory_certificates_baseline(self):
        """Generated helpers may differ between original and verified sources."""
        import shutil
        from types import SimpleNamespace
        from .review import emit_patches
        from .runtime import manifest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'input';source.mkdir()
            baseline=root/'baseline';(baseline/'work').mkdir(parents=True)
            final=root/'final';(final/'candidate').mkdir(parents=True)
            original='theorem spare : True := .intro\ntheorem target : True := .intro\n'
            verified='theorem target : True := .intro\n'
            for path,text in [(source,original),(baseline/'work',original),(final/'candidate',verified)]:
                (path/'M.lean').write_text(text)
                (path/'lean-toolchain').write_text('fixture-pin\n')
            (final/'result').symlink_to('candidate',target_is_directory=True)
            (final/'gate.json').write_text(json.dumps({'passed':True,'tier':'kernel','versions':{}}))
            (final/'plan.json').write_text('{}')
            (baseline/'identity.json').write_text('{}')
            out=root/'patch-pass';destination=root/'published-patches';comparisons=[]
            class Runner:
                def check(self,*a,**kw):pass
                def admit(self,*a,**kw):pass
                def run(self,label,argv,cwd,output=None):
                    if label=='patch-diff':output.write_text('fixture patch bytes\n')
                    if label=='patch-reset':(cwd/'M.lean').write_text(original)
                    if label=='patch-apply':(cwd/'M.lean').write_text(verified)
                    return {'exit_code':0}
            class Adapter:
                def discover(self,path):return 'Fixture',{'M':path/'M.lean'},None,Path('.lake/packages')
                def build(self,*a):return []
                def index(self,path,*a):
                    self._check_verified(path)
                    return [{'module':'M','helper':'new-proof-helper'}]
                def _check_verified(self,path):
                    if (path/'M.lean').read_text()!=verified:
                        raise ValueError('inventory helper absent from this baseline')
                def gate(self,*a,**kw):return {'passed':True,'tier':'kernel'}
                def compare(self,candidate,reference,owners,trusted,gate):
                    self._check_verified(reference)
                    if manifest(candidate)!=manifest(reference):raise ValueError('zero-edit inventory baseline differs')
                    comparisons.append((candidate,reference));return gate
            adapter=Adapter()
            def clone(before,after,*a,**kw):shutil.copytree(before,after)
            def inventory(before,after,*a):
                self.assertEqual(before,after)
                return {'passed':True,'generated_changes':[]}
            pipeline=SimpleNamespace(args=SimpleNamespace(emit_patches=destination,target=['target'],merged=True,jobs=1),
                                     runner=Runner(),out=root/'trim-output',state=root/'trim-state',use_checked_modules=lambda adapter:None)
            with patch('stage1.review.validate_patch_input',return_value=(source,'','commit')), \
                 patch('stage1.__main__.clone_baseline',side_effect=clone), \
                 patch('stage1.__main__.target_owners',return_value={'target':'M'}), \
                 patch('stage1.adapter.target_spec',return_value=(['target'],None)), \
                 patch('stage1.adapter.adapter_for',return_value=adapter), \
                 patch('stage1.v01.emitted_artifacts'), \
                 patch('stage1.compiled_cache.load',return_value=None), \
                 patch('stage1.fastmap.classify',return_value={}), \
                 patch('stage1.generated_inventory.prepare',return_value={}), \
                 patch('stage1.generated_inventory.check',side_effect=inventory):
                emit_patches(pipeline,source,baseline,final,out)
            self.assertEqual(comparisons,[(out/'candidate',(final/'candidate').resolve())])
            self.assertEqual((source/'M.lean').read_text(),original)
            self.assertTrue(json.loads((out/'gate.json').read_text())['passed'])

    def test_fast_dependency_guard_uses_lake_quoted_directory_semantics(self):
        from .v01 import compiled_input_ready, lake_package_directory_name
        cases={'normal':'normal','«doc-gen4»':'doc-gen4','scope.«pkg-name»':'scope.pkg-name',
               '«pkg.with.dot»':'pkg.with.dot'}
        for encoded,name in cases.items():self.assertEqual(lake_package_directory_name(encoded),name)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);lib=root/'.lake/build/lib/lean';lib.mkdir(parents=True);(lib/'M.olean').write_bytes(b'compiled fixture marker')
            package=root/'.lake/packages/doc-gen4';package.mkdir(parents=True)
            (root/'lake-manifest.json').write_text(json.dumps({'packages':[{'type':'git','name':'«doc-gen4»'}]}))
            compiled_input_ready(root)
            package.rmdir()
            with self.assertRaisesRegex(ValueError,'will not fetch missing'):compiled_input_ready(root)
            # A directory named after the quoted spelling is not Lake's path.
            (root/'.lake/packages/«doc-gen4»').mkdir()
            with self.assertRaisesRegex(ValueError,'will not fetch missing'):compiled_input_ready(root)

    def test_package_directory_decoding_rejects_escape_and_malformed_names(self):
        from .v01 import lake_package_directory_name
        for name in ['', '[anonymous]', '«..»','«/tmp»','«x/y»','«x\\y»','«bad','bad»','«x»tail','x..y','x.','«»','«x«y»','x\n','«x\x00»']:
            with self.subTest(name=name),self.assertRaises(ValueError):lake_package_directory_name(name)

    def test_resume_never_upgrades_a_completed_legacy_gate_receipt(self):
        from .v01 import check_resume_identity
        from .dependency_audit import POLICY
        expected={'input':'fixture','gate_policy':POLICY}
        with self.assertRaisesRegex(ValueError,'gate policy differs'):
            check_resume_identity({'input':'fixture'},expected)
        with self.assertRaisesRegex(ValueError,'gate policy differs'):
            check_resume_identity({'input':'fixture','gate_policy':'earlier-policy'},expected)
        check_resume_identity(dict(expected),expected)
        with self.assertRaisesRegex(ValueError,'arguments differ'):
            check_resume_identity({**expected,'input':'other'},expected)
        # Fewer jobs or more memory can finish the same run.
        limits={**expected,'jobs':12,'memory_gib':51}
        check_resume_identity(limits,{**limits,'jobs':3,'memory_gib':60})
        with self.assertRaisesRegex(ValueError,'arguments differ'):
            check_resume_identity({**limits,'input':'other'},limits)

    def test_cli_default_volume_growth_cap_is_100_gb(self):
        from .v01 import main
        with patch('stage1.v01.Pipeline') as pipeline:
            self.assertEqual(main(['report','fixture','--target','t','--out','fixture-report']),0)
            self.assertEqual(pipeline.call_args.args[0].max_run_bytes,100_000_000_000)

    def test_copied_dependency_can_be_unsealed_without_touching_seed(self):
        import shutil
        from .storage import writable_clone
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);seed=root/'seed';seed.mkdir();(seed/'module').write_bytes(b'cached')
            (seed/'module').chmod(0o444)
            clone=root/'clone';shutil.copytree(seed,clone)
            class Check:
                def check(self,*args):pass
            self.assertEqual(writable_clone(clone,Check()),1)
            self.assertFalse((seed/'module').stat().st_mode & 0o200)
            self.assertTrue((clone/'module').stat().st_mode & 0o200)
            self.assertEqual((clone/'module').read_bytes(),b'cached')

    def test_unsafe_optional_build_is_a_miss_before_workspace_changes(self):
        from unittest.mock import Mock
        from .__main__ import clone_baseline_seed, UnsafeBuildLink
        from .v01 import reuse_cached_build
        with tempfile.TemporaryDirectory() as d, patch.object(sys, 'platform', 'darwin'):
            root = Path(d)
            seed, out = root / 'seed', root / 'run'
            lake = seed / 'work/.lake'
            lake.mkdir(parents=True)
            (seed / 'identity.json').write_text('{}')
            base = out / 'input'
            current = base / '.lake'
            current.mkdir(parents=True)
            (current / 'existing').write_text('keep')
            runner = Mock()
            for link in ('../outside', str(lake / 'absolute')):
                with self.subTest(link=link):
                    (lake / 'link').symlink_to(link)
                    reuse_cached_build(seed, base, {}, runner, out, out)
                    miss = json.loads((out / 'baseline-cache-miss.json').read_text())
                    self.assertIn('escapes', miss['reason'])
                    self.assertFalse(miss['cloned'])
                    self.assertFalse((out / 'warm-baseline.json').exists())
                    self.assertFalse((out / 'preseed-lake').exists())
                    self.assertEqual((current / 'existing').read_text(), 'keep')
                    with self.assertRaises(UnsafeBuildLink):
                        clone_baseline_seed(seed, base, {}, runner)
                    with self.assertRaisesRegex(ValueError, 'identity differs'):
                        reuse_cached_build(seed, base, {'changed': True}, runner, out, out)
                    runner.run.assert_not_called()
                    (lake / 'link').unlink()
            (lake / 'link').symlink_to('local')
            with patch('stage1.storage.writable_clone'):
                reuse_cached_build(seed, base, {}, runner, out, out)
            runner.run.assert_called_once()
            self.assertTrue((out / 'warm-baseline.json').exists())
            self.assertEqual((out / 'preseed-lake/existing').read_text(), 'keep')

    def test_lake_sees_the_address_from_the_manifest(self):
        """Otherwise each Lake process writes it to .git/config, and two at once fail."""
        from .runtime import lake_environment
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);url='https://github.com/leanprover-community/plausible'
            package=root/'.lake/packages/plausible';package.mkdir(parents=True)
            rules=root/'gitconfig';rules.write_text('[url "git@github.com:"]\n\tinsteadOf = https://github.com/\n')
            def address(env):
                return subprocess.run(['git','remote','get-url','origin'],cwd=package,env=env,check=True,capture_output=True,text=True).stdout.strip()
            with patch.dict('os.environ',GIT_CONFIG_GLOBAL=str(rules),GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_COUNT='1',
                            GIT_CONFIG_KEY_0='user.name',GIT_CONFIG_VALUE_0='Someone'):
                self.assertIsNone(lake_environment(root))
                for cmd in (['init','-q'],['remote','add','origin',url]):subprocess.run(['git',*cmd],cwd=package,check=True)
                rev='a'*40;(package/'.git/HEAD').write_text(rev+'\n')
                manifest=dict(packagesDir='.lake/packages',packages=[dict(type='git',name='plausible',url=url,rev=rev),
                                                                     dict(type='path',name='here',dir='here')])
                (root/'lake-manifest.json').write_text(json.dumps(manifest))
                (package/'.git/HEAD').write_text('ref: refs/heads/main\n')
                self.assertTrue(address(None).startswith('git@github.com:'))
                (package/'.git/HEAD').write_text(rev+'\n')
                env=lake_environment(root)
                self.assertEqual(env['GIT_CONFIG_KEY_0'],'user.name')
                (package/'.git/HEAD').write_text('ref: refs/heads/main\n')
                self.assertEqual(address(env),url)
                # Lake still has to fetch this one, so the user's rules apply.
                self.assertIsNone(lake_environment(root))

    def test_lake_sets_up_the_environment_once_for_each_configuration(self):
        from .runtime import Runner,without_lake
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();tools=root/'tools';tools.mkdir();project=root/'project';project.mkdir()
            calls=root/'calls'
            (tools/'lake').write_text(f'''#!/bin/sh
echo "$@" >> {calls}
[ -e {root}/broken ] && exit 1
shift
if [ $# = 0 ]; then echo "LEAN_PATH=$PWD/lib"; echo "LEAN_CC="; echo "PATH=$PWD/bin:$PATH"; exit 0; fi
LEAN_PATH="$PWD/lib" PATH="$PWD/bin:$PATH" exec "$@"
''')
            (tools/'lake').chmod(0o755)
            command=['lake','env','sh','-c','echo $LEAN_PATH ${LEAN_CC-unset} $PATH']
            def asked():
                lines=calls.read_text().splitlines() if calls.exists() else []
                calls.unlink(missing_ok=True);return lines
            with patch.dict('os.environ',PATH=f'{tools}:{os.environ["PATH"]}',LEAN_CC='clang'):
                # Lake might have to download something here, so it runs the command itself.
                self.assertEqual(without_lake(command,project)[0],command)
                self.assertEqual(asked(),[])
                (project/'lake-manifest.json').write_text('{"packages":[]}');(project/'lakefile.toml').write_text('name="a"')
                evidence=root/'evidence';evidence.mkdir();runner=Runner(evidence,60)
                receipts=[runner.run('show',command,project) for _ in range(3)]
                self.assertEqual(asked(),['env'])
                self.assertEqual((evidence/receipts[2]['log']).read_text().split(' ')[:2],[f'{project}/lib','unset'])
                self.assertTrue(all(r['argv']==command and 'lake_env' in r for r in receipts))
                (project/'lakefile.toml').write_text('name="b"')
                runner.run('show',command,project);self.assertEqual(asked(),['env'])
                self.assertEqual(without_lake(['lake','build'],project)[0],['lake','build'])
                (root/'broken').write_text('');(project/'lakefile.toml').write_text('name="c"')
                self.assertEqual(without_lake(command,project)[0],command)
                (root/'broken').unlink();(project/'lakefile.toml').write_text('name="d"')
                (project/'lake-manifest.json').write_text('{"packages":[{"type":"git","name":"x","url":"u","rev":"r"}]}')
                self.assertEqual(without_lake(command,project)[0],command)

    def test_baseline_cache_binds_gate_identity_and_compiled_bytes(self):
        from .storage import remember_baseline,cached_baseline
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);cache=root/'cache';cache.mkdir();seed=root/'baseline';seed.mkdir()
            work=seed/'work';art=work/'.lake/build/lib/lean/M.olean';art.parent.mkdir(parents=True);art.write_bytes(b'compiled')
            identity=dict(source_tree_sha256='original',targets=['t'],files={})
            for name,value in [('identity',identity),('checkpoint',dict(complete=True,baseline_passed=True)),('gate',dict(passed=True,tier='kernel'))]:
                (seed/(name+'.json')).write_text(json.dumps(value))
            remember_baseline(cache,seed)
            self.assertEqual(cached_baseline(cache,identity),seed)
            self.assertIsNone(cached_baseline(cache,{**identity,'targets':['other']}))
            art.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'compiled artifact changed'):cached_baseline(cache,identity)
            # A run doesn't need the earlier build. It continues without it, and says why.
            from .v01 import earlier_build
            evidence=root/'evidence';evidence.mkdir();note=evidence/'baseline-cache-miss.json'
            self.assertIsNone(earlier_build(cache,identity,lambda:None,evidence))
            self.assertIn('compiled artifact changed',json.loads(note.read_text())['reason'])
            art.unlink();self.assertIsNone(earlier_build(cache,identity,lambda:None,evidence))
            self.assertIn('artifact set changed',json.loads(note.read_text())['reason'])
            art.write_bytes(b'compiled');self.assertEqual(earlier_build(cache,identity,lambda:None,evidence),seed)
            for name in ('checkpoint','identity'):
                text=(seed/(name+'.json')).read_text();(seed/(name+'.json')).unlink()
                self.assertIsNone(earlier_build(cache,identity,lambda:None,evidence))
                (seed/(name+'.json')).write_text(text)
            # Limits still stop the run.
            from .runtime import BudgetExceeded
            with self.assertRaises(BudgetExceeded):earlier_build(cache,identity,Mock(side_effect=BudgetExceeded('time')),evidence)
            (seed/'gate.json').write_text(json.dumps(dict(passed=False,tier='kernel')))
            with self.assertRaisesRegex(ValueError,'completed kernel baseline'):remember_baseline(cache,seed)

    def test_shared_caches_reuse_pin_but_isolate_compilers(self):
        from .storage import cache_layout
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            a,paths=cache_layout(base,'leanprover/lean4:v4.36.0','a'*40)
            (paths['MATHLIB_CACHE_DIR']/'content-addressed.ltar').write_bytes(b'cache')
            b,again=cache_layout(base,'leanprover/lean4:v4.36.0','a'*40)
            self.assertEqual(a,b)
            self.assertEqual((again['MATHLIB_CACHE_DIR']/'content-addressed.ltar').read_bytes(),b'cache')
            other,_=cache_layout(base,'leanprover/lean4:v4.37.0-rc1','b'*40)
            self.assertNotEqual(a,other)
            (a/'identity.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'compiler identity'):cache_layout(base,'leanprover/lean4:v4.36.0','a'*40)

    def test_real_volume_cap_admits_steps_and_survives_resume(self):
        from .storage import create_budget,VolumeBudget
        from .runtime import BudgetExceeded
        with tempfile.TemporaryDirectory() as d,patch('stage1.volume_guard.active',return_value=None):
            root=Path(d);path=root/'volume-budget.json'
            def disk(free):return type('Usage',(),{'free':free})()
            with patch('stage1.storage.shutil.disk_usage',return_value=disk(1000)):
                create_budget(path,root,600)
            budget=VolumeBudget(path)
            with patch('stage1.storage.shutil.disk_usage',return_value=disk(700)):
                self.assertTrue(budget.sample(need=100,reserve=50)['admitted'])
                with self.assertRaisesRegex(BudgetExceeded,'volume-growth cap'):budget.sample(need=250,reserve=50)
            # Another writer frees space; resume must preserve the high-water
            # mark, rather than silently granting the command a new budget.
            with patch('stage1.storage.shutil.disk_usage',return_value=disk(1000)):
                create_budget(path,root,600)
                self.assertEqual(VolumeBudget(path).sample()['peak_volume_growth_bytes'],300)
                with self.assertRaisesRegex(ValueError,'Resume storage'):create_budget(path,root,601)
            with patch('stage1.storage.shutil.disk_usage',return_value=disk(350)):
                row=budget.sample(enforce=False)
                self.assertFalse(row['admitted'])
                self.assertEqual(row['peak_volume_growth_bytes'],650)

    def test_finished_scratch_defaults_to_proposal_and_protects_result(self):
        from .storage import finished_scratch
        with tempfile.TemporaryDirectory() as d:
            state=Path(d);passes=state/'passes';passes.mkdir()
            for name in ('failed','kept'):
                work=passes/name/'candidate';ir=work/'.lake/build/ir';ir.mkdir(parents=True)
                (ir/'M.olean').write_bytes(b'generated')
                (ir/'M.setup.json').write_text('{}')
                (work/'M.lean').write_text('theorem t : True := .intro')
            (passes/'kept/result').symlink_to('candidate',target_is_directory=True)
            proposal=finished_scratch(state)
            self.assertEqual(proposal['erased_files'],0)
            self.assertEqual(len(proposal['proposals']),1)
            self.assertTrue((passes/'failed/candidate/.lake/build/ir/M.olean').exists())
            row=finished_scratch(state,erase=True)
            self.assertEqual(row['erased_files'],1)
            self.assertTrue((passes/'failed/candidate/.lake/build/ir/M.setup.json').exists())
            self.assertTrue((passes/'failed/candidate/M.lean').exists())
            self.assertTrue((passes/'kept/candidate/.lake/build/ir/M.olean').exists())

    def test_runner_refuses_build_at_run_cap_before_start(self):
        from .runtime import Runner,BudgetExceeded,STOP_RESERVE
        from .storage import create_budget
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);ev=root/'evidence';ev.mkdir();path=root/'volume-budget.json'
            create_budget(path,root,STOP_RESERVE+1024)
            with patch.dict(os.environ,PROOF_REDUCER_VOLUME_BUDGET=str(path)):
                runner=Runner(ev,60)
                with self.assertRaisesRegex(BudgetExceeded,'volume-growth cap'):
                    runner.run('build-modules',[sys.executable,'-c',f'open({str(root/"should-not-exist")!r},"w").write("bad")'],root)
            self.assertFalse((root/'should-not-exist').exists())

    def test_review_export_admission_before_output_exists_without_volume_guard(self):
        from .review import admit_destination
        from .runtime import Runner
        with tempfile.TemporaryDirectory() as d,patch('stage1.volume_guard.active',return_value=None):
            root=Path(d);ev=root/'evidence';ev.mkdir()
            runner=Runner(ev,60)
            row=admit_destination(runner,'export-review',root/'missing'/'nested',1024,basis='regression: output is not created yet')
            self.assertTrue(row['admitted']);self.assertFalse((root/'missing').exists())

    def test_keep_policy_exact_names_and_unknown_rejection(self):
        from .review import read_keep,keep_owners
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'keep';p.write_text('# comment\n_root_.N.foo\nN.foo # reason\n')
            self.assertEqual(read_keep(p),['N.foo'])
            index=[dict(module='M',declarations=[dict(name='N.foo',canonical_module='Owner')])]
            self.assertEqual(keep_owners(index,read_keep(p)),{'N.foo':'Owner'})
            with self.assertRaisesRegex(ValueError,'not found'):keep_owners(index,['missing'])
            p.write_text('two names')
            with self.assertRaisesRegex(ValueError,'one fully qualified'):read_keep(p)

    def test_patch_input_requires_clean_commit(self):
        from .review import validate_patch_input
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            subprocess.run(['git','init','--quiet',str(root)],check=True)
            (root/'A.lean').write_text('theorem a : True := .intro\n')
            subprocess.run(['git','add','.'],cwd=root,check=True)
            subprocess.run(['git','-c','user.name=Fixture','-c','user.email=','commit','--quiet','-m','fixture'],cwd=root,check=True)
            self.assertEqual(validate_patch_input(root)[1],'')
            (root/'A.lean').write_text('changed')
            with self.assertRaisesRegex(ValueError,'clean committed'):validate_patch_input(root)

    def test_missing_emitted_artifact_refuses_gate_with_receipt(self):
        from .v01 import emitted_artifacts
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);receipt=root/'artifacts.json'
            with self.assertRaisesRegex(ValueError,'missing before gate'):
                emitted_artifacts(root,{'Root':root/'Root.lean'},receipt)
            self.assertFalse(json.loads(receipt.read_text())['passed'])
    def test_emission_audits_generated_owner_changes_but_not_source_or_unknown(self):
        from copy import deepcopy
        from .test_expected_inventory import fixture
        from .v01 import emission_inventory_plan
        from .generated_inventory import check
        before,_,mapping=fixture()
        baseline,expected=emission_inventory_plan(before,mapping,'Output')
        after=deepcopy(baseline)
        after[2]['declarations'][0]['canonical_module']='Right'
        audit=check(baseline,after,[],expected)
        self.assertEqual(audit['change_counts'],{'owner_change':1})
        self.assertEqual(audit['generated_changes'][0]['source_key'],['foo'])
        for kind in ('source','unknown','source-looking-generated','new-module'):
            bad=deepcopy(after);plan=expected
            if kind=='source':bad[0]['declarations'][0]['canonical_module']='Right'
            elif kind=='unknown':bad[0]['declarations'].append(dict(key=['unknown'],canonical_module='Base',theorem=True))
            elif kind=='new-module':bad.append(dict(module='Unplanned',declarations=[]))
            else:
                authored=deepcopy(mapping)
                authored['commands'].append(dict(id=2,anchors=['foo.congr_simp']))
                _,plan=emission_inventory_plan(before,authored,'Output')
            with self.subTest(kind=kind),self.assertRaises(ValueError):
                check(baseline,bad,[],plan)

    def test_supported_rc2_and_fail_fast(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'lean-toolchain').write_text(PIN433RC2)
            self.assertEqual(compiler_pin(root),PIN433RC2)
            runner=type('Runner',(),{'evidence':root})()
            self.assertEqual(adapter_for(root,runner,None,[], 'kernel').__class__,Lean433RC2)
            (root/'lean-toolchain').write_text('leanprover/lean4:v4.28.0')
            with self.assertRaisesRegex(ValueError,'Unsupported Lean'):
                compiler_pin(root)
    def test_private_git_cache_context_preserves_identity(self):
        from .v01 import preserve_git_context
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            state=Path(d);source=state/'input';source.mkdir();root=state/'work';root.mkdir()
            for folder in (source,root):(folder/'Tracked.lean').write_text('theorem t : True := True.intro\n')
            subprocess.run(['git','init','-q',str(source)],check=True)
            subprocess.run(['git','add','.'],cwd=source,check=True)
            subprocess.run(['git','-c','user.name=Fixture','-c','user.email=','commit','-qm','fixture'],cwd=source,check=True)
            def git(folder,*args):return subprocess.check_output(['git',*args],cwd=folder,text=True).strip()
            before=git(source,'status','--porcelain')
            class LocalRunner:
                def run(self,label,args,cwd):subprocess.run(args,cwd=cwd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                def admit(self,*args,**kwargs):pass
            preserve_git_context(source,root,state,LocalRunner())
            self.assertEqual(git(root,'rev-parse','HEAD'),git(source,'rev-parse','HEAD'))
            self.assertEqual(git(root,'status','--porcelain'),'')
            self.assertEqual(git(source,'status','--porcelain'),before)
            self.assertFalse((root/'.git/objects/info/alternates').exists())
            preserve_git_context(source,root,state,LocalRunner())

    def test_configured_challenge_metadata_never_imports_with_solution(self):
        from .adapter import PIN
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'lean-toolchain').write_text(PIN)
            runner=type('Runner',(),{'evidence':root})()
            adapter=adapter_for(root,runner,{'challenge_module':'Challenge'},['used'],'kernel')
            calls=[]
            def native(root,label,args,payload):
                calls.append(payload['modules'])
                return ([{'module':m,'declarations':[]} for m in payload['modules']],{})
            adapter.native=native
            rows=adapter.index(root,['Solution','Challenge'])
            self.assertEqual({r['module'] for r in rows},{'Solution','Challenge'})
            self.assertEqual(calls,[['Solution'],['Challenge']])
            calls.clear();adapter.config=None;adapter.index(root,['Solution','Challenge'])
            self.assertEqual(calls,[['Challenge','Solution']])

    def test_ilean_v6_and_v5_preserve_reference_identities_and_ranges(self):
        from .ilean import normalize
        entry={'definition':None,'usages':[[1,2,1,4,'α']]}
        old={'version':5,'module':'M','decls':{'foo':[0,0,1,4,0,4,0,7]},'directImports':[['D',False]],'references':{json.dumps({'c':{'m':'D','n':'D.foo'}},separators=(',',':')):entry,json.dumps({'f':{'m':'M','i':'x'}},separators=(',',':')):entry}}
        new={**old,'version':6,'references':[[0,'D','D.foo'],entry,[1,'M','x'],entry]}
        before,after=normalize(old,'M'),normalize(new,'M')
        self.assertEqual(before['references'],after['references'])
        self.assertEqual(before['decls'],after['decls'])
        self.assertEqual(after['wire_version'],6)
        self.assertEqual(len(after['references']),2)
        from copy import deepcopy
        cases=[{**new,'version':7},{**new,'module':'Other'},{**new,'references':[[0,'D','f']]},{**new,'references':[[2,'D','f'],entry]},{**new,'references':[[True,'D','f'],entry]},{**new,'references':[[0,'D','f'],entry,[0,'D','f'],entry]},{**new,'references':[[0,'D','f'],[]]}]
        for value in cases:
            with self.subTest(value=value),self.assertRaises(ValueError):normalize(value,'M')

    def test_full_baseline_scope_needs_no_repeated_native_imports(self):
        from .v01 import compiled_module_paths
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);paths={m:root/(m+'.lean') for m in ('Root','Dep','Unused')}
            class Adapter:
                def new_path(self,*args):raise AssertionError('Full built scope must not re-import roots')
            self.assertEqual(compiled_module_paths(Adapter(),root,paths,set(paths)),paths)
            with self.assertRaisesRegex(ValueError,'unknown'):compiled_module_paths(Adapter(),root,paths,{'Missing'})
            class Narrow:
                def new_path(self,*args):return root/'request'
                def native(self,*args):return ['Root','Dep','Mathlib.Other'],{}
            subset=compiled_module_paths(Narrow(),root,paths,{'Root'})
            self.assertEqual(set(subset),{'Root','Dep'})
            self.assertNotIn('Unused',subset)

    def test_cache_hook_uses_cli_python_with_an_older_ambient_python(self):
        from .v01 import python_shims
        with tempfile.TemporaryDirectory() as d:
            state=Path(d);(state/'cache').mkdir();ambient=state/'ambient';ambient.mkdir()
            old=ambient/'python3';old.write_text('#!/bin/sh\necho old-system-python\nexit 23\n');old.chmod(0o755)
            class Admission:
                def admit(self,*args,**kwargs):pass
            aliases=python_shims(state,Admission())
            env=dict(os.environ,PATH=str(aliases)+os.pathsep+str(ambient))
            probe=subprocess.run(['python3','-I','-c','import sys; assert sys.version_info >= (3,11); print(sys.version_info[:2])'],env=env,capture_output=True,text=True)
            self.assertEqual(probe.returncode,0,probe.stderr)
            self.assertNotIn('old-system-python',probe.stdout)
            self.assertEqual((aliases/'python3').resolve(),Path(sys.executable).resolve())
            self.assertEqual(python_shims(state,Admission()),aliases)
            (aliases/'python').unlink();(aliases/'python').write_text('not an owned alias')
            with self.assertRaisesRegex(ValueError,'owned symlink'):python_shims(state,Admission())

    def test_compiler_registry_is_cli_interface(self):
        from .adapter import COMPILERS, ExportKernelAdapter, replays_fresh
        from .v01 import SUPPORTED
        self.assertEqual(SUPPORTED,{pin:spec.commit for pin,spec in COMPILERS.items()})
        for spec in COMPILERS.values():self.assertEqual(spec.release_candidate,'-rc' in spec.version)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);runner=type('Runner',(),{'evidence':root})()
            for version in [s.version for pin,s in COMPILERS.items() if s.version>'4.35' and s.protocol is ExportKernelAdapter]:
                pin='leanprover/lean4:v'+version
                (root/'lean-toolchain').write_text(pin)
                adapter=adapter_for(root,runner,None,[],'kernel')
                self.assertIsInstance(adapter,ExportKernelAdapter)
                self.assertEqual(adapter.version,version)
                self.assertEqual(adapter.commit,SUPPORTED[compiler_pin(root)])
        fresh={spec.version for pin,spec in COMPILERS.items() if replays_fresh(pin)}
        self.assertEqual({v for v in fresh if not v.startswith(('4.32.','4.33.','4.34.'))},set())
        self.assertEqual(len(fresh),9)

    def test_unsupported_source_precedes_full_inventory(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'input';source.mkdir()
            (source/'lean-toolchain').write_text('leanprover/lean4:v4.28.0')
            p=object.__new__(Pipeline);p.args=Namespace(project=str(source),subdir='');p.out=root/'output'
            with patch('stage1.v01.manifest',side_effect=AssertionError('should not inventory')):
                with self.assertRaisesRegex(ValueError,'Unsupported Lean'):p.source()
    def test_project_subdir_cannot_escape_pinned_source(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'input';source.mkdir();other=root/'other';other.mkdir()
            (source/'alias').symlink_to(other,target_is_directory=True)
            p=object.__new__(Pipeline);p.args=Namespace(project=str(source),subdir='../other')
            with self.assertRaisesRegex(ValueError,'inside the input'):p.source()
            p.args.subdir='alias'
            with self.assertRaisesRegex(ValueError,'escapes the input'):p.source()
    def test_compiler_selection_does_not_execute_ambient_elan_shim(self):
        from argparse import Namespace
        from .adapter import PIN
        from .v01 import SUPPORTED
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);shim=root/'elan';(shim/'bin').mkdir(parents=True)
            (shim/'bin/lean').write_text('must not run')
            state=root/'state';cached=state/'cache/lean-4.35.0-unit'
            (cached/'bin').mkdir(parents=True);(cached/'bin/lean').write_text('compiler')
            (cached/'lib/lean').mkdir(parents=True);(cached/'lib/lean/Init.olean').write_text('init')
            p=object.__new__(Pipeline);p.args=Namespace(toolchain_dir=None);p.state=state
            p.set_toolchain=__import__('unittest.mock',fromlist=['Mock']).Mock()
            with patch('stage1.v01.shutil.which',return_value=str(shim/'bin/lean')),patch('stage1.v01.Path.home',return_value=root/'home'),patch('stage1.v01.subprocess.check_output',return_value='Lean version 4.35.0, '+SUPPORTED[PIN]) as version:
                self.assertEqual(p.toolchain(PIN),cached)
                self.assertEqual(version.call_args.args[0][0],str(cached/'bin/lean'))
                self.assertEqual(version.call_count,1)
    def test_machine_defaults_scale_with_the_machine(self):
        self.assertEqual(defaults(8*2**30,2),(1,6))
        self.assertEqual(defaults(16*2**30,8),(3,12))
        self.assertEqual(defaults(64*2**30,12),(12,51))
        self.assertEqual(defaults(256*2**30,64),(51,204))
    def test_runner_uses_the_requested_memory_budget(self):
        from .runtime import Runner
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'PROOF_REDUCER_RSS_KIB':str(100*2**20)}):
            self.assertEqual(Runner(Path(d),60,minimum_free=1).footprint_limit_bytes,100*2**30)
    def test_local_dependency_must_stay_in_copy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'lakefile.toml').write_text('name="test"\n[[require]]\nname="dep"\npath="../external"\n')
            with self.assertRaisesRegex(ValueError,'escapes the copied project'):
                validate_local_dependencies(root)
            (root/'lakefile.toml').write_text('name="test"\n[[require]]\nname="dep"\npath="vendor/dep"\n')
            validate_local_dependencies(root)
    def test_partially_qualified_target_build_hints(self):
        with tempfile.TemporaryDirectory() as d:
            paths={k:Path(d)/(k+'.lean') for k in ('Proof','Challenge','Other')}
            paths['Proof'].write_text('namespace A\npublic theorem B.C.t : True := .intro\nend A\n')
            paths['Challenge'].write_text('namespace A.B\nlemma C.t : True := sorry\nend A.B\n')
            paths['Other'].write_text('-- theorem B.C.t : True := .intro\ntheorem B.C.t.more : True := .intro\n')
            self.assertEqual(target_candidates(paths,['A.B.C.t']),{'Proof'})
            with self.assertRaisesRegex(ValueError,'Cannot find'):
                target_candidates({'Other':paths['Other']},['A.B.C.t'])
            paths['Other'].write_text('namespace A\n@[simp] noncomputable def IsNice : Prop := True\nstructure Shape where\n  n : Nat\nend A\n')
            self.assertEqual(target_candidates({'Other':paths['Other']},['A.IsNice','A.Shape']),{'Other'})
    def test_report_order_and_per_pass_deltas_after_resume(self):
        rows=[{'pass':name,'scopes':{'closure':{'before':{'lines':100},'after':{'lines':after}},
                                  'whole_package':{'before':{'lines':100},'after':{'lines':after}}}}
              for name,after in [('reference-A-generated-audit',70),('sweep',80),('baseline',100),('module-closure',100)]]
        result=measured_rows(rows)
        self.assertEqual([r['pass'] for r in result],['baseline','module-closure','sweep','reference-A-generated-audit'])
        self.assertEqual(result[-1]['scopes']['closure']['before']['lines'],80)
        self.assertEqual(rows[0]['scopes']['closure']['before']['lines'],100)
    def test_nested_output_fails_without_touching_input(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)
            with self.assertRaisesRegex(ValueError,'disjoint'):
                Pipeline(Namespace(project=str(source),out=source/'out'))
            self.assertEqual(list(source.iterdir()),[])
    def test_missing_external_mount_never_adopts_internal_parent(self):
        path=Path('/Volumes')/'ProofReducerMissingUnitFixtureNeverCreated'/'output'
        with patch.dict(os.environ,{},clear=True),patch('stage1.v01.sys.platform','darwin'),patch('stage1.v01.subprocess.check_output') as query:
            with self.assertRaisesRegex(ValueError,'refusing internal fallback'):
                external_environment(path)
            query.assert_not_called()
    def test_output_parent_alias_and_emitted_leaf_resume(self):
        from argparse import Namespace
        import signal
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'input';source.mkdir();physical=root/'physical';physical.mkdir()
            alias=root/'alias';alias.symlink_to(physical,target_is_directory=True)
            args=Namespace(project=str(source),out=alias/'output',resume=False,target=['t'],subdir='',jobs=1,memory_gib=8,max_seconds=60)
            signals={s:signal.getsignal(s) for s in (signal.SIGTERM,signal.SIGINT)}
            try:
                with patch.dict(os.environ,dict(os.environ)),patch('stage1.v01.external_environment'):
                    first=Pipeline(args);first.heavy_lock.close()
                    self.assertEqual(first.out,physical.resolve()/'output')
                    candidate=first.state/'candidate';candidate.mkdir()
                    first.out.symlink_to(candidate,target_is_directory=True)
                    args.resume=True
                    second=Pipeline(args);second.heavy_lock.close()
                    self.assertEqual(second.state,first.state)
                    self.assertEqual(second.out,first.out)
            finally:
                for s,handler in signals.items():signal.signal(s,handler)
    def test_output_config_preserves_options_and_replaces_dead_defaults(self):
        import tomllib
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'evidence').mkdir()
            (root/'lakefile.toml').write_text('name="fixture"\ndefaultTargets=["Dead"]\n[leanOptions]\nautoImplicit=false\n[[lean_lib]]\nname="Dead"\n')
            name=configure_output(root,{'t':'Kept'},root/'evidence')
            data=tomllib.loads((root/'lakefile.toml').read_text())
            self.assertEqual(data['defaultTargets'],[name])
            self.assertEqual(data['leanOptions'],{'autoImplicit':False})
            self.assertEqual(data['lean_lib'][0]['name'],'Dead')
    def test_candidate_selection_excludes_sorry_challenge(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);paths={}
            for name,proof in [('Challenge','sorry'),('Solution','True.intro')]:
                paths[name]=root/(name+'.lean')
                paths[name].write_text('namespace Demo\ntheorem t : True := '+proof+'\nend Demo\n')
            self.assertEqual(target_candidates(paths,['Demo.t']),{'Solution'})
    def test_a_comparator_file_says_which_file_proves_its_results(self):
        from .adapter import solution_targets
        from .v01 import find_targets
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);paths={}
            for name,text in {'Solution':'import Proofs\ntheorem A.t : True := A.u\n','Proofs':'theorem A.u : True := trivial\n',
                              'Draft':'theorem A.t : True := trivial\ntheorem A.other : True := trivial\n'}.items():
                paths[name]=root/(name+'.lean');paths[name].write_text(text)
            (root/'entry').mkdir()
            (root/'entry/comparator.json').write_text(json.dumps(dict(challenge_module='C',solution_module='Solution',theorem_names=['A.t','A.u'])))
            find=lambda *targets:find_targets(paths,list(targets),None,solution_targets(root,targets))
            self.assertEqual(find('A.t','A.u'),{'Solution','Proofs'})
            self.assertEqual(find('A.t','A.u','A.other'),{'Solution','Proofs','Draft'})
            # Without all of its results, the Comparator file says nothing.
            self.assertEqual(find('A.t'),{'Solution','Draft'})
    def test_safe_file_link_copy_and_escape_rejection(self):
        from .runtime import manifest,Runner
        from .__main__ import copy_source
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'source';source.mkdir();(root/'evidence').mkdir()
            (source/'README.md').write_text('human-written control\n')
            (source/'docs').mkdir();link=source/'docs/README.md';link.symlink_to('../README.md')
            with self.assertRaisesRegex(ValueError,'non-regular'):manifest(source)
            files=manifest(source,allow_internal_file_links=True)
            out=root/'copy';copy_source(source,out,files,Runner(root/'evidence',60),allow_internal_file_links=True)
            self.assertTrue(link.is_symlink())
            self.assertFalse((out/'docs/README.md').is_symlink())
            self.assertEqual(manifest(out),files)
            (source/'escape').symlink_to(root/'evidence',target_is_directory=True)
            with self.assertRaisesRegex(ValueError,'inside the input'):
                manifest(source,allow_internal_file_links=True)
    def test_resume_rejects_artifact_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); artifact=root/'gate.json'; artifact.write_text('{}')
            from .runtime import sha
            p=object.__new__(Pipeline)
            p.checkpoint={'passes':{'test':{'path':str(root),'artifacts':{str(artifact):sha(artifact)}}}}
            self.assertEqual(p.phase('test',lambda _:self.fail('reran completed phase')),root)
            artifact.write_text('{"passed":false}')
            with self.assertRaisesRegex(ValueError,'artifact changed'):
                p.phase('test',lambda _:None)
    def test_local_source_is_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/'source'; source.mkdir();(source/'lean-toolchain').write_text(PIN433RC2)
            p=object.__new__(Pipeline);p.args=type('Args',(),{'project':str(source),'subdir':''})()
            p.out=root/'out';p.checkpoint={};p.save=lambda phase,**kw:p.checkpoint.update(**kw)
            self.assertEqual(p.source(),source.resolve())
            (source/'Extra.lean').write_text('theorem t : True := .intro')
            with self.assertRaisesRegex(ValueError,'Input source changed'):p.source()

@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE')=='1','opt-in full native pipeline')
class NativePipelineTests(unittest.TestCase):
    def test_report_keep_and_directory_patches_end_to_end(self):
        from .runtime import manifest
        root=Path(tempfile.mkdtemp(prefix='v02-review-'));source=root/'input';source.mkdir()
        print('Review fixture evidence: '+str(root),flush=True)
        from .adapter import PIN
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (source/'lakefile.toml').write_text('name = "Fixture"\ndefaultTargets = ["Fixture"]\n[[lean_lib]]\nname = "Fixture"\nglobs = ["Fixture.*"]\n')
        (source/'Fixture').mkdir()
        (source/'Fixture/A.lean').write_text('def needed : Nat := 0\ntheorem spare : True := .intro\n')
        (source/'Fixture/Extra.lean').write_text('def keepDependency : Nat := 7\ndef maintainerKept : Nat := keepDependency\ntheorem spareExtra : True := .intro\n')
        (source/'Fixture.lean').write_text('import Fixture.A\ntheorem used : needed = 0 := rfl\ntheorem spareRoot : True := .intro\n')
        with (source/'Fixture.lean').open('a') as f:
            for i in range(20):
                f.write(f'theorem repeatProof{i} : True := .intro\n')
        (source/'.proof-reducer-keep').write_text('repeatProof19\n')
        (source/'README.md').write_text('Keep `spareRoot` for other users.\n')
        # Keep a separately compiled challenge with the same theorem name.
        with (source/'lakefile.toml').open('a') as cfg:cfg.write('[[lean_lib]]\nname = "Challenge"\n')
        (source/'Challenge.lean').write_text('import Fixture.A\naxiom used : needed = 0\n')
        (source/'comparator.json').write_text(json.dumps(dict(challenge_module='Challenge',solution_module='Fixture',theorem_names=['used'],definition_names=[],permitted_axioms=['propext','Quot.sound','Classical.choice'])))
        # A committed lockfile makes the private snapshot initially identical to HEAD.
        (source/'.gitignore').write_text('.lake/\n')
        subprocess.run(['lake','update'],cwd=source,check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['git','init','--quiet',str(source)],check=True)
        subprocess.run(['git','add','.'],cwd=source,check=True)
        subprocess.run(['git','-c','user.name=Fixture','-c','user.email=','commit','--quiet','-m','input'],cwd=source,check=True)
        before=manifest(source);keep=root/'keep.txt';keep.write_text('maintainerKept\n')
        common=[str(source),'--target','used','--jobs','1','--keep',str(keep)]
        report=root/'review'
        run=subprocess.run([sys.executable,'-B','-m',V01,'report',*common,'--out',str(report)],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        review=json.loads((report/'report.json').read_text())
        names={n for r in review['removable_declarations'] for n in r['names']}
        self.assertIn('spare',names);self.assertNotIn('maintainerKept',names);self.assertNotIn('keepDependency',names)
        self.assertFalse(review['input_edited']);self.assertIsNone(review['proposal_gate_tier'])
        self.assertEqual(before,manifest(source))
        out=root/'trimmed';patches=root/'patches'
        run=subprocess.run([sys.executable,'-B','-m',V01,'trim',*common,'--out',str(out),'--include','spare','--include','Fixture.Extra','--emit-patches',str(patches)],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        if sys.platform=='darwin':
            warm=out.with_name(out.name+'.proof-reducer')/'passes/baseline-01/evidence/warm-baseline.json'
            self.assertTrue(warm.is_file(),'second command must COW-clone the shared exact baseline')
            self.assertTrue(json.loads(warm.read_text())['all_baseline_gates_rerun'])
        summary=json.loads((patches/'summary.json').read_text())
        self.assertEqual(summary['profile'],'cleanup')
        cleaned=(out/'Fixture.lean').read_text()
        self.assertIn('spareRoot',cleaned)
        self.assertNotIn('repeatProof0 ',cleaned)
        self.assertIn('repeatProof19 ',cleaned)
        choice=(out/'report.md').read_text().split("Maintainer's choice",1)[1]
        self.assertIn("<code>spareRoot</code> in <code>Fixture.lean</code>\n"
                      "  - Kept for review — documented declaration or module\n"
                      "  - README.md line 1 — <code>Keep \x60spareRoot\x60 for other users.</code>",choice)
        rows=json.loads((out/'report.json').read_text())['maintainers_choice']
        item=next(r for r in rows if 'spareRoot' in r['names'])
        self.assertEqual(item['mentions'][0]['quote'],'Keep \x60spareRoot\x60 for other users.')
        self.assertEqual(summary['gate_tier'],'kernel');self.assertGreaterEqual(summary['patch_count'],2)
        for row in summary['patches']:
            subprocess.run(['git','apply','--check',str(patches/row['file'])],cwd=source,check=True)
        self.assertIn('maintainerKept',(out/'Fixture/Extra.lean').read_text())
        self.assertIn('keepDependency',(out/'Fixture/Extra.lean').read_text())
        self.assertEqual(before,manifest(source))
        run=subprocess.run([sys.executable,'-B','-m',V01,'trim',*common,'--out',str(out),'--include','spare','--include','Fixture.Extra','--emit-patches',str(patches),'--resume'],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        row=summary['patches'][0];patch_file=patches/row['file'];saved=patch_file.read_bytes()
        patch_file.write_bytes(saved+b'\n# tampered\n')
        run=subprocess.run([sys.executable,'-B','-m',V01,'trim',*common,'--out',str(out),'--include','spare','--include','Fixture.Extra','--emit-patches',str(patches),'--resume'],capture_output=True,text=True)
        self.assertNotEqual(run.returncode,0);self.assertIn('patch bytes changed',run.stderr)
        patch_file.write_bytes(saved)
        ordinary=root/'ordinary'
        run=subprocess.run([sys.executable,'-B','-m',V01,'trim',*common,'--out',str(ordinary)],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertIn('maintainerKept',(ordinary/'Fixture/Extra.lean').read_text())
        self.assertIn('keepDependency',(ordinary/'Fixture/Extra.lean').read_text())
        self.assertEqual(before,manifest(source))

    def test_end_to_end_and_resume(self):
        from .fixture import create_project
        from .runtime import manifest, sha
        # Native receipts survive failures for diagnosis and gate reproducibility.
        with nullcontext(tempfile.mkdtemp(prefix='v01-native-')) as d:
            print('Native fixture evidence: '+d, flush=True)
            root=Path(d); source=root/'source';source.mkdir();create_project(source)
            (source/'lakefile.toml').write_text((source/'lakefile.toml').read_text().replace('["Fixture"]','["Fixture", "Extra"]')+'\n[[lean_lib]]\nname="Extra"\n')
            (source/'Extra.lean').write_text('theorem irrelevantExtra : True := .intro\n')
            if os.getenv('PROOF_REDUCER_TEST_LEAN_CONFIG')=='1':
                (source/'lakefile.toml').unlink()
                (source/'lakefile.lean').write_text('import Lake\nopen Lake DSL\npackage Fixture\ndef retainedConfigSentinel : Nat := 42\n@[default_target]\nlean_lib Fixture where\n  globs := #[.one `Fixture, .submodules `Fixture]\n@[default_target]\nlean_lib Extra\n')
            (source/'README.md').write_text('control fixture\n');(source/'docs').mkdir()
            (source/'docs/README.md').symlink_to('../README.md')
            before=manifest(source,allow_internal_file_links=True);out=root/'out'
            argv=[sys.executable,'-B','-m',V01,'trim',str(source),
                  '--target','used','--out',str(out),'--slow','--jobs','1','--max-seconds','43200']
            result=subprocess.run(argv,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(before,manifest(source,allow_internal_file_links=True))
            self.assertTrue((source/'docs/README.md').is_symlink())
            self.assertFalse((out/'docs/README.md').is_symlink())
            self.assertFalse((out/'Fixture/Unused.lean').exists())
            report=json.loads((out/'report.json').read_text())
            self.assertEqual(report['gate_tier'],'kernel')
            self.assertTrue(report['complete'])
            emitted=out.with_name(out.name+'.proof-reducer')/'passes/emit-01'
            checked=json.loads((emitted/'emitted-artifacts.json').read_text())
            self.assertTrue(checked['passed']);self.assertTrue(checked['before_gate'])
            self.assertTrue(any(row['module'].startswith('ProofReducerTrimmed') for row in checked['modules']))
            for row in checked['modules']:
                artifact=out/row['outputs']['.olean']['path']
                self.assertTrue(artifact.is_file(),str(artifact))
                self.assertEqual(sha(artifact),row['outputs']['.olean']['sha256'])
            gate=json.loads((emitted/'gate.json').read_text())
            self.assertTrue(gate['emitted_artifacts']['before_gate'])
            baseline=next(row for row in report['passes'] if row['pass']=='baseline')
            self.assertLess(baseline['scopes']['closure']['before']['files'],baseline['total']['before']['files'])
            self.assertTrue((out.with_name(out.name+'.proof-reducer')/'input-file-links.json').is_file())
            if os.getenv('PROOF_REDUCER_TEST_LEAN_CONFIG')=='1':
                self.assertIn('retainedConfigSentinel',(out/'lakefile.lean').read_text())
            result=subprocess.run([*argv,'--resume'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            with (out/'Fixture.lean').open('a') as file:
                file.write('\ntheorem unplannedOutputChange : True := .intro\n')
            result=subprocess.run([*argv,'--resume'],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            report=json.loads((out.with_name(out.name+'.proof-reducer')/'report.json').read_text())
            self.assertFalse(report['complete'])
            self.assertIsNone(report['gate_tier'])

    def test_warm_cached_unimported_root_is_materialized_before_gate(self):
        """Resume at emission into fresh scratch using the first run's cache."""
        from .fixture import create_project
        # Keep every fixture run and its receipts for diagnosis.
        root=Path(tempfile.mkdtemp(prefix='v01-warm-root-'))
        source=root/'source';source.mkdir();create_project(source)
        config=source/'lakefile.toml'
        config.write_text('enableArtifactCache = true\n'+config.read_text())
        for number in (1,2):
            out=root/f'out{number}'
            argv=[sys.executable,'-B','-m',V01,'trim',str(source),'--target','used',
                  '--out',str(out),'--slow','--jobs','1','--max-seconds','43200']
            state=root/(out.name+'.proof-reducer')
            if number==2:
                first=root/'out1.proof-reducer'
                checkpoint=json.loads((first/'checkpoint.json').read_text())
                checkpoint['passes'].pop('emit');checkpoint['attempts']['emit']=0
                checkpoint.update(complete=False,gate_tier=None,phase='emit')
                (state/'cache').mkdir(parents=True)
                (state/'cache/lake').symlink_to(first/'cache/lake',target_is_directory=True)
                (state/'checkpoint.json').write_text(json.dumps(checkpoint))
                argv.append('--resume')
            run=subprocess.run(argv,capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            check=json.loads((state/'passes/emit-01/emitted-artifacts.json').read_text())
            for row in check['modules']:
                self.assertTrue((out/row['outputs']['.olean']['path']).is_file())
            if number==2:
                trace=out/'.lake/build/lib/lean/ProofReducerTrimmed.trace'
                self.assertTrue(json.loads(trace.read_text()).get('synthetic'),
                                'regression must actually exercise a Lake artifact-cache hit')


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'requires native Lake package-name control')
class NativePackageDirectoryTests(unittest.TestCase):
    def test_directory_decoder_matches_stock_lake_manifest_entries(self):
        from .v01 import lake_package_directory_name
        from .runtime import Runner
        root=Path(tempfile.mkdtemp(prefix='stage1-lake-package-name-')).resolve();evidence=root/'evidence';evidence.mkdir()
        entries=[dict(name=n,type='git',url='https://example.invalid/fixture.git',rev='0'*40,inherited=False)
                 for n in ['normal','«doc-gen4»','scope.«pkg-name»','«pkg.with.dot»']]
        if os.getenv('STAGE1_TEST_PACKAGE_MANIFEST'):
            entries+=json.loads(Path(os.environ['STAGE1_TEST_PACKAGE_MANIFEST']).read_text())['packages']
        helper=root/'PackageDirectories.lean'
        helper.write_text("""import Lake.Load.Manifest
open Lean Lake
unsafe def main (args : List String) : IO Unit := do
  let [input, output] := args | throw (IO.userError "expected input output")
  let value ← IO.ofExcept <| Json.parse (← IO.FS.readFile input)
  let entries ← IO.ofExcept (fromJson? value : Except String (Array PackageEntry))
  IO.FS.writeFile output ((toJson (entries.map PackageEntry.dirName)).compress ++ "\\n")
""")
        request=root/'request.json';output=root/'output.json';request.write_text(json.dumps(entries))
        Runner(evidence,120).run('stock-lake-package-directory-control',['lean','--run',str(helper),str(request),str(output)],root)
        self.assertEqual(json.loads(output.read_text()),[lake_package_directory_name(e['name'])for e in entries])
