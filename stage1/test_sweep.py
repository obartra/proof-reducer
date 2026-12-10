"""Safety checks for compiled-range mapping and bounded restoration."""
import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys
import os
import signal
import time

from .core import Edit
from .fastmap import Positions, classify, module_ranges
from .sweep import bisect_restore, checkpoint_edits, leaves_first


class SweepMechanics(unittest.TestCase):
    def test_permission_denial_requires_confirmed_absence_of_living_group_members(self):
        from contextlib import redirect_stderr
        from io import StringIO
        from unittest.mock import patch
        from .build_capture import signal_group
        denied = PermissionError(1, 'Operation not permitted')
        with patch('stage1.build_capture.os.killpg', side_effect=denied):
            with patch('stage1.build_capture.subprocess.check_output', return_value='123 Z+\n124 S\n'):
                with redirect_stderr(StringIO()):
                    signal_group(123, signal.SIGKILL)
            with patch('stage1.build_capture.subprocess.check_output', return_value='123 S\n'):
                with self.assertRaises(PermissionError):signal_group(123, signal.SIGKILL)
            with patch('stage1.build_capture.subprocess.check_output', side_effect=OSError('ps failed')):
                with self.assertRaises(PermissionError):signal_group(123, signal.SIGKILL)

    def test_checkpoint_requires_stopped_identical_mapping_and_exact_classified_subset(self):
        from dataclasses import asdict
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'ordinary').mkdir()
            edit=Edit('M',0,4,(('dead',),))
            for path,data in [('identity.json',{'baseline':'same'}),
                              ('mapping-reference.json',{'sha256':'mapping'}),
                              ('checkpoint.json',{'complete':True}),
                              ('ordinary/restore.json',{'accepted_build_only':[asdict(edit)]})]:
                (root/path).write_text(json.dumps(data))
            self.assertEqual(checkpoint_edits(root,{'baseline':'same'},'mapping',[edit]),[edit])
            for identity,mapping,proposals in [({'baseline':'different'},'mapping',[edit]),
                                               ({'baseline':'same'},'other',[edit]),
                                               ({'baseline':'same'},'mapping',[])]:
                with self.assertRaises(ValueError):checkpoint_edits(root,identity,mapping,proposals)
            (root/'checkpoint.json').write_text('{"complete": false}')
            with self.assertRaisesRegex(ValueError,'stopped'):checkpoint_edits(root,{'baseline':'same'},'mapping',[edit])

    def test_full_sweep_and_classification_refuse_resolved_baseline_subtrees_before_writing(self):
        from argparse import Namespace
        from .classify import run as classify_run
        from .sweep import run as sweep_run
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);source=root/'source';source.mkdir();(source/'keep').write_text('original')
            retained=root/'retained';retained.mkdir();(retained/'work').symlink_to(source,target_is_directory=True)
            accepted=root/'accepted';accepted.mkdir();(accepted/'result').symlink_to(source,target_is_directory=True)
            args=Namespace(out=source/'must-not-be-created',resume_verified=retained,accepted_run=accepted,
                reuse_cone_from=root/'cone',classification=root/'classification',inventory_from=[])
            for run in [classify_run,sweep_run]:
                with self.assertRaisesRegex(ValueError,'disjoint'):run(args)
                self.assertFalse(args.out.exists())
                self.assertEqual((source/'keep').read_text(),'original')

    def test_build_capture_only_short_circuits_definite_compiler_errors(self):
        capture=str(Path(__file__).with_name('build_capture.py'))
        started=time.monotonic()
        p=subprocess.run([sys.executable,capture,sys.executable,'-c',
            "import time;print('error: X.lean:1:2: Unknown identifier',flush=True);time.sleep(60)"],capture_output=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertLess(time.monotonic()-started,10)
        p=subprocess.run([sys.executable,capture,sys.executable,'-c',
            "print('warning: example text error: X.lean:1:2:')"],capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr)
        p=subprocess.run([sys.executable,capture,sys.executable,'-c',
            "import os,signal;os.kill(os.getpid(),signal.SIGTERM)"],capture_output=True)
        self.assertEqual(p.returncode,-signal.SIGTERM,p.stderr)
        p=subprocess.run([sys.executable,capture,sys.executable,'-c',
            "import os,signal;os.kill(os.getpid(),signal.SIGKILL)"],capture_output=True,timeout=10)
        self.assertEqual(p.returncode,-signal.SIGKILL,p.stderr)

    def test_build_capture_forwards_external_stop_and_reaps_its_group(self):
        capture=str(Path(__file__).with_name('build_capture.py'))
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'child.pid'
            p=subprocess.Popen([sys.executable,capture,sys.executable,'-c',
                'import os,pathlib,time,subprocess,sys,json;g=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"]);pathlib.Path('+repr(str(path))+').write_text(json.dumps([os.getpid(),g.pid]));time.sleep(60)'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            until=time.monotonic()+5
            while not path.exists()and time.monotonic()<until:time.sleep(.01)
            self.assertTrue(path.exists())
            pid,grandchild=json.loads(path.read_text());p.send_signal(signal.SIGTERM);p.communicate(timeout=10)
            self.assertEqual(p.returncode,-signal.SIGTERM)
            with self.assertRaises(ProcessLookupError):os.kill(pid,0)
            state=subprocess.run(['ps','-p',str(grandchild),'-o','stat='],capture_output=True,text=True).stdout.strip()
            self.assertTrue(not state or state.startswith('Z'),state)

    def test_wrappers_stop_at_namespace_and_include_only_contiguous_in_prefixes(self):
        text='open A\nnamespace N\nvariable {n : Nat}\nset_option maxRecDepth 1000 in\nomit n in\ntheorem foo : True := by trivial\n'
        row=[5,0,5,len(text.splitlines()[5]),5,8,5,11]
        groups,_,_,_=module_ranges(text.encode(),{'decls':{'N.foo':row}})
        self.assertEqual(text.encode()[groups[0]['start']:].decode(),text[text.index('set_option'):])
        text='open A in\n#check Nat\nnamespace N\ntheorem foo : True := by trivial\n'
        row=[3,0,3,len(text.splitlines()[3]),3,8,3,11]
        groups,_,_,_=module_ranges(text.encode(),{'decls':{'N.foo':row}})
        self.assertEqual(groups[0]['start'],len(text[:text.index('theorem')].encode()))
        text='open A\n'+'\n'*1000+'#check Nat\ntheorem foo : True := by trivial\n'
        row=[1002,0,1002,len(text.splitlines()[1002]),1002,8,1002,11]
        groups,_,_,_=module_ranges(text.encode(),{'decls':{'foo':row}})
        self.assertEqual(groups[0]['start'],len(text[:text.index('theorem')].encode()))

    def test_imported_helper_uses_defining_file_and_counts_every_compiled_copy(self):
        from .sizes import size_scopes
        source = {'A':b'def foo := 0\n', 'B':b'theorem live : True := by trivial\n'}
        def decl(n,m):return {'name':n,'key':n.split('.'),'canonical_module':m}
        index=[{'module':'A','imports':['Init'],'declarations':[decl('foo','A')]},
               {'module':'B','imports':['Init','A'],'declarations':[decl('foo.eq_1','B'),decl('live','B')]}]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);paths={m:root/(m+'.lean') for m in source}
            for m,raw in source.items():
                paths[m].write_bytes(raw)
                p=root/'.lake/build/lib/lean'/(m+'.ilean');p.parent.mkdir(parents=True,exist_ok=True)
                # B's copied parent range belongs to A, not to B's theorem.
                ds={'foo':[0,0,0,12,0,4,0,7]} if m=='A' else {
                    'foo':[0,0,0,12,0,4,0,7], 'live':[0,0,0,32,0,8,0,12]}
                p.write_text(json.dumps({'version':5,'module':m,'decls':ds,'directImports':[]if m=='A'else[['A',False,False,False]],'references':{}}))
            data=classify(index,[['live']],source,paths,root)
            self.assertEqual(data['summary']['upper_bound_removal']['declarations'],2)
            self.assertEqual(set(tuple(k)for k in data['edits'][0]['keys']),{('foo',),('foo','eq_1')})
            edits=[Edit(e['module'],e['start'],e['end'],e['keys'])for e in data['edits']]
            counts=size_scopes(index,source,{'A','B'},[],edits,global_families=True)
            self.assertEqual(counts['closure']['after']['declarations'],1)
            from .accounting import account
            audit=account(index,[['live']],{},source,edits,global_families=True)
            self.assertEqual(audit['buckets']['removed']['count'],2)
            self.assertEqual(audit['outside_cone_kept'],0)

    def test_unicode_lsp_positions_and_generated_family_retention(self):
        text = 'def α😀 := 0\n@[simp] theorem tagged : True := by trivial\ninstance inst : Inhabited Nat := ⟨0⟩\ndef dead := 2\n'
        data = text.encode()
        positions = Positions(data)
        self.assertEqual(data[positions.byte(0, 4):positions.byte(0, 7)].decode(), 'α😀')
        with self.assertRaises(ValueError):
            positions.byte(0, 6)
        lines = text.splitlines()
        starts = [0]
        for line in text.splitlines(keepends=True):
            starts.append(starts[-1]+len(line.encode()))
        decls = {}
        for i, name in enumerate(['live', 'tagged', 'inst', 'dead']):
            decls[name] = [i, 0, i, len(lines[i].encode('utf-16-le'))//2, i, 4, i, 5]
        names = ['live', 'live.aux', 'tagged', 'inst', 'dead', 'orphan']
        row = {'module': 'M', 'imports': ['Init', 'Init'], 'declarations':[
            {'key': n.split('.'), 'name': n, 'canonical_module': 'M'} for n in names]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root/'M.lean';source.write_bytes(data)
            path = root/'.lake/build/lib/lean/M.ilean';path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'version':5,'module':'M','directImports':[], 'decls':decls,'references':{}}))
            mapped = classify([row], [['live']], {'M':data}, {'M':source}, root)
            buckets = {r['name']:r.get('bucket') for r in mapped['records']}
            self.assertEqual(buckets['live.aux'], 'generated_helper_of_in_cone_command')
            self.assertEqual(buckets['tagged'], 'syntax_attribute_scoped_initialize')
            self.assertEqual(buckets['inst'], 'instance')
            self.assertEqual(buckets['orphan'], 'unmapped')
            self.assertEqual([e['keys'] for e in mapped['edits']], [(('dead',),)])
            self.assertEqual(mapped['summary']['upper_bound_removal']['declarations'],1)

    def test_module_leaves_first_then_command_bisection_restores_culprit(self):
        rows = [{'module':'Leaf','imports':['Base']},{'module':'Base','imports':[]}]
        edits = [Edit('Base',0,1,(('base',),)), Edit('Leaf',0,1,(('safe',),)), Edit('Leaf',2,3,(('bad',),))]
        groups = leaves_first(rows, edits)
        self.assertEqual([g[0].module for g in groups], ['Leaf','Base'])
        attempts=[]
        def attempt(es):
            attempts.append([e.keys[0][0] for e in es])
            return edits[2] not in es and (edits[0] not in es or edits[1] in es)
        accepted, restored = bisect_restore(groups, attempt, lambda a,r: None)
        self.assertEqual(set(accepted),set(edits[:2]))
        self.assertEqual(set(restored),{edits[2]})
        self.assertEqual(attempts[0],['safe','bad'])
        self.assertEqual(attempts[1],['base'])


if __name__ == '__main__':
    unittest.main()
