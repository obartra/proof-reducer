import json
from pathlib import Path
import tempfile
import unittest
from .archive_profile import parse_trace,compare_results

class ProfileFixtures(unittest.TestCase):
    def test_receipt_requires_every_declaration_phase_and_completion(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'trace';rows=[dict(module='A',event=e)for e in ['begin','module-data','imports','checked','complete']]
            p.write_text('\n'.join(map(json.dumps,rows)))
            with self.assertRaises(ValueError):parse_trace(p,['A'])
    def test_no_switch_from_partial_or_unauditable_benchmark(self):
        result=compare_results(dict(groups=[dict(modules=['A'])]),dict(done={}))
        self.assertFalse(result['switch_admitted']);self.assertFalse(result['per_declaration_agreement'])

import os
@unittest.skipUnless(os.getenv('STAGE1_TEST_ARCHIVE_NATIVE')=='1','requires pinned 4.33.1')
class ProfileNativeFixtures(unittest.TestCase):
    def test_shared_import_replay_matches_stock_and_rejects_context_change(self):
        from .archive_cut import configure
        from .archive_kernel import ArchiveRunner
        from .runtime import atomic,CommandFailed
        root=Path(tempfile.mkdtemp(prefix='stage1-replay-profile-')).resolve();project=root/'project'
        (project/'src').mkdir(parents=True);art=project/'.lake/build/lib/lean';art.mkdir(parents=True)
        toolchain=Path(os.environ['LEAN_SYSROOT']);(project/'lean-toolchain').write_text('leanprover/lean4:v4.33.1\n')
        evidence=root/'records';evidence.mkdir();runner=ArchiveRunner(evidence,180);configure(project,toolchain)
        for name,source in {'A':'theorem a : True := True.intro\n','B':'theorem b : True := True.intro\n','C':'import A\ntheorem c : True := a\n',
            'Bad':'import Lean\nset_option debug.skipKernelTC true in\nrun_elab Lean.addDecl (.thmDecl { name := `broken, levelParams := [], type := Lean.mkConst ``False, value := Lean.mkConst ``True.intro, all := [`broken] })\n'}.items():
            (project/'src'/f'{name}.lean').write_text(source)
            runner.run('compile-profile-control',[str(toolchain/'bin/lean'),'--root=src','-o',str(art/(name+'.olean')),'src/'+name+'.lean'],project)
        helper=Path(__file__).with_name('ReplayProfile.lean');all_rows=[]
        for mode in ['stock','lifetime','shared']:
            request=evidence/(mode+'.json');trace=evidence/(mode+'.jsonl');atomic(request,dict(mode=mode,modules=['A','B']))
            runner.run('profile-native-'+mode,[str(toolchain/'bin/lean'),'--run',str(helper),str(request),str(trace)],project)
            all_rows.append([r['rows']for r in parse_trace(trace,['A','B'])if r['event']=='declarations'])
        self.assertEqual(all_rows[0],all_rows[1]);self.assertEqual(all_rows[0],all_rows[2])
        for label,modules,fragment in [('different',['A','C'],'exactly equal import'),('bad-proof',['Bad'],'')]:
            request=evidence/(label+'.json');trace=evidence/(label+'.jsonl');atomic(request,dict(mode='shared',modules=modules))
            with self.assertRaises(CommandFailed)as failure:
                runner.run('profile-native-'+label,[str(toolchain/'bin/lean'),'--run',str(helper),str(request),str(trace)],project)
            if fragment:self.assertIn(fragment,(evidence/failure.exception.receipt['log']).read_text())
            self.assertFalse(any(r['event']=='complete'and r['module']==modules[-1]for r in parse_trace(trace,modules,complete=False)))
