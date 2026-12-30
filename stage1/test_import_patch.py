"""Full native import trimming through the patch gate."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .adapter import PIN
from .shared_replay import V01


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'requires pinned Lean')
class NativeImportPatch(unittest.TestCase):
    def test_redundant_and_required_edges(self):
        root = Path(tempfile.mkdtemp(prefix='import-patch-'))
        source = root/'source'
        (source/'Fixture').mkdir(parents=True)
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN', PIN)+'\n')
        (source/'lakefile.toml').write_text(
            'name="Fixture"\ndefaultTargets=["Fixture"]\n[[lean_lib]]\nname="Fixture"\nglobs=["Fixture.*"]\n')
        (source/'Fixture/A.lean').write_text('def leftValue : Nat := 1\n')
        (source/'Fixture/B.lean').write_text('import Fixture.A\ndef rightValue := leftValue + 1\n')
        (source/'Fixture/C.lean').write_text('def total : Nat := 3\n')
        original = ('import Fixture.B\nimport Fixture.A\nimport Fixture.C\n'
                    'theorem target : leftValue + rightValue = total := rfl\n'
                    'theorem unusedLemma : True := .intro\n')
        (source/'Fixture.lean').write_text(original)
        for args in [('init','-q'), ('add','.'), ('-c','user.name=Fixture','-c',
                     'user.email=fixture@example.invalid','commit','-qm','Fixture')]:
            subprocess.run(['git',*args], cwd=source, check=True)
        empty = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),
            '--target','target','--jobs','1','--memory-gib','8','--max-seconds','900',
            '--out',str(root/'empty'),'--emit-patches',str(root/'none')],
            capture_output=True, text=True)
        self.assertEqual(empty.returncode,0,empty.stdout+empty.stderr)
        self.assertIn("No generated leftovers found. 1 other unused declarations are listed for you "
                      "to choose from. Use \x60--include\x60 or \x60--profile extract\x60.",empty.stdout)
        self.assertFalse((root/'none').exists())
        self.assertTrue(json.loads((root/'empty/report.json').read_text())['empty_cleanup'])
        self.assertNotIn('merged-candidate',json.loads((root/'empty.proof-reducer/checkpoint.json').read_text())['passes'])
        run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),
            '--target','target','--jobs','1','--memory-gib','8','--max-seconds','900',
            '--profile','cleanup','--trim-imports','--out',str(root/'out'),'--emit-patches',str(root/'series')],
            capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        patch = json.loads((root/'series/summary.json').read_text())
        receipt = patch['import_trimming']
        self.assertTrue(receipt['ordered_imports_verified'])
        self.assertEqual((receipt['explicit_before'],receipt['explicit_after']), (4,3))
        self.assertTrue(json.loads(Path(patch['gate_path']).read_text())['passed'])
        self.assertEqual((source/'Fixture.lean').read_text(), original)
        expected = original.replace('import Fixture.A\n','')
        self.assertEqual((root/'out/Fixture.lean').read_text().strip(), expected.strip())
        self.assertEqual(json.loads((root/'out/report.json').read_text())['import_trimming'], receipt)

        # Remove the only redundant edge from the fixture, retaining the unused theorem.
        (source/'Fixture.lean').write_text(expected)
        subprocess.run(['git','-c','user.name=Fixture','-c','user.email=fixture@example.invalid',
                        'commit','-qam','Keep required edges'], cwd=source,check=True)
        neither=subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),
            '--target','target','--jobs','1','--memory-gib','8','--max-seconds','900',
            '--trim-imports','--out',str(root/'review'),'--emit-patches',str(root/'no-series')],
            capture_output=True,text=True)
        self.assertEqual(neither.returncode,0,neither.stdout+neither.stderr)
        message='No generated leftovers or removable imports found.'
        self.assertIn(message,neither.stdout)
        self.assertIn(message,(root/'review/report.md').read_text())
        report=json.loads((root/'review/report.json').read_text())
        self.assertEqual(report['import_review'],dict(imports_checked=True,explicit_before=3,explicit_after=3))
        self.assertIsNone(report['proposal_gate_tier'])
        self.assertFalse(os.path.lexists(root/'no-series'))
        passes=json.loads((root/'review.proof-reducer/checkpoint.json').read_text())['passes']
        self.assertNotIn('patches',passes)
        self.assertFalse((Path(passes['merged-candidate']['path'])/'gate.json').exists())

    def test_patches_for_a_project_whose_default_build_fails(self):
        # Issue 76. No file matches the default library, so plain `lake build` fails before and after.
        root = Path(tempfile.mkdtemp(prefix='broken-default-')); source = root/'source'
        (source/'App/Num').mkdir(parents=True)
        for path, text in {
                'lean-toolchain': os.getenv('STAGE1_FIXTURE_PIN', PIN)+'\n',
                'lakefile.lean': 'import Lake\nopen Lake DSL\npackage app\n@[default_target] lean_lib App\n'
                                 'lean_lib App.Num where\n  globs := #[`App.Num.+]\n',
                'App/Num/A.lean': 'theorem unused : 1 = 1 := rfl\ntheorem base : 2 = 2 := rfl\n',
                'App/Num/B.lean': 'import App.Num.A\ntheorem main : 2 = 2 := base\n'}.items():
            (source/path).write_text(text)
        for cmd in (['lake','update'], ['git','init','-q'], ['git','add','.'],
                    ['git','-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Fixture']):
            subprocess.run(cmd, cwd=source, check=True, capture_output=True)
        run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','main','--jobs','1',
            '--memory-gib','6','--profile','extract','--out',str(root/'out'),'--emit-patches',str(root/'series')],
            capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        summary = json.loads((root/'series/summary.json').read_text())
        self.assertIn('Plain `lake build` fails on the original project', summary['scope'])
        self.assertEqual(summary['patch_count'], 1)
        self.assertTrue(json.loads(Path(summary['gate_path']).read_text())['passed'])
        self.assertNotIn('unused', (root/'out/App/Num/A.lean').read_text())
