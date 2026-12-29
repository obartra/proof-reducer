"""Files with nothing left go, and lemmas that only a build can judge are tried."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .core import Edit, overlay
from .empty_files import empty, plan, reconnect, simple
from .shared_replay import V01


def header(*imports, module=True):
    entries, at = [], 7
    for name in imports:
        entries.append(dict(name=name.strip('-'), exported=not name.startswith('-'), meta=False, all=False, start=at, end=at + 5))
        at += 6
    return dict(module=module, prelude=False, imports=entries)


class EmptyFileTests(unittest.TestCase):
    def test_overlay_replaces_an_import_and_deletes_below_it(self):
        source = b'import A\n\ntheorem t : True := .intro\n'
        edits = [Edit('M', 10, 36, ()), Edit('M', 0, 8, (), text='import B\nimport C')]
        self.assertEqual(overlay(source, edits).split(), b'import B import C'.split())
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            overlay(source, [Edit('M', 0, 8, (), text='x'), Edit('M', 4, 9, (), text='y')])

    def test_only_a_header_comments_and_a_section_count_as_empty(self):
        for rest, expected in ((b'/-! docs -/\n@[expose] public section\nX', True), (b'X', True), (b'#check 1\nX', False),
                               (b'section\nX\nend', False), (b'open Nat\nX', False)):
            source = b'import A\n' + rest
            at = source.index(b'X')
            commands = {'M': [dict(id=1, start=at, end=at + 1)]}
            headers = {'M': dict(module=False, prelude=False, imports=[dict(name='A', exported=True, meta=False, all=False, start=0, end=8)])}
            with self.subTest(rest=rest):
                self.assertEqual(empty(commands, {1}, {'M': source}, headers), {'M'} if expected else set())
                self.assertEqual(empty(commands, set(), {'M': source}, headers), set())

    def test_imports_move_through_deleted_files(self):
        headers = dict(Top=header('Gone', 'Base'), Private=header('-Gone'), Old=header('Gone', module=False),
                       Gone=header('Deep', '-Hidden', 'Base'), Deep=header('Mathlib.X'), Base=header())
        text = {e.module: e.text for e in reconnect({'Gone', 'Deep'}, headers)}
        self.assertEqual(text, dict(Top='public import Mathlib.X', Private='import Mathlib.X\nimport Base',
                                    Old='import Mathlib.X\nimport Hidden\nimport Base'))
        self.assertEqual(plan({}, {1}, {}, headers, []), ([], []))

    def test_unusual_imports_keep_the_file(self):
        headers = dict(A=header('B'), B=header('C'), C=header())
        headers['A']['imports'][0]['all'] = True
        self.assertEqual(simple(headers), {'C'})


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'opt-in native pipeline')
class NativeEmptyFileTests(unittest.TestCase):
    def test_empty_file_goes_and_only_the_needed_lemma_stays(self):
        from .adapter import PIN
        root = Path(tempfile.mkdtemp(prefix='empty-files-')).resolve(); source = root/'input'; (source/'App').mkdir(parents=True)
        for path, text in {
                'lean-toolchain': os.getenv('STAGE1_FIXTURE_PIN', PIN) + '\n',
                'lakefile.toml': 'name = "app"\ndefaultTargets = ["App"]\n[[lean_lib]]\nname = "App"\nglobs = ["App.+"]\n',
                'App/Base.lean': 'def f (n : Nat) : Nat := n + 1\ndef g (n : Nat) : Nat := n * 2\n',
                'App/Needed.lean': 'import App.Base\n@[simp] theorem f_eq (n : Nat) : f n = n + 1 := rfl\n',
                'App/Spare.lean': 'import App.Needed\n@[simp] theorem g_eq (n : Nat) : g n = n * 2 := rfl\n',
                'App/Middle.lean': '/-! Nothing here is used. -/\nimport App.Spare\ntheorem unused : True := .intro\n'.replace('/-! Nothing here is used. -/\n', '')
                                   + '/-! Nothing here is used. -/\n',
                'App/Main.lean': 'import App.Middle\ntheorem main (n : Nat) (h : g n = 4) : f n = n + 1 ∧ g n = 4 := by\n  constructor\n  · simp\n  · exact h\n'}.items():
            (source/path).write_text(text)
        run = subprocess.run([sys.executable, '-B', '-m', V01, 'trim', str(source), '--target', 'main', '--out', str(root/'out'),
                              '--jobs', '1', '--memory-gib', '6', '--max-seconds', '1500'], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual({p.name for p in (root/'out/App').iterdir()}, {'Base.lean', 'Needed.lean', 'Main.lean'})
        self.assertIn('import App.Needed\n', (root/'out/App/Main.lean').read_text())
        self.assertIn('f_eq', (root/'out/App/Needed.lean').read_text())
        state = root/'out.proof-reducer'
        final = Path(json.loads((state/'checkpoint.json').read_text())['passes']['merged-candidate']['path'])
        stats = json.loads((final/'batch-recovery.json').read_text())
        self.assertEqual(stats['optional']['removed'], 1)


if __name__ == '__main__':
    unittest.main()
