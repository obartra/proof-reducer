"""Hints about lemmas that a proof uses without naming them."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .core import Edit, overlay
from .hidden_uses import blame, original_place, place, read
from .shared_replay import V01


class HiddenUses(unittest.TestCase):
    def test_places_survive_the_edits(self):
        original = 'theorem α : A := x\n\ntheorem gone : B := y\n\ntheorem β : C := by ∀ bad\n'.encode()
        start = original.index(b'theorem gone')
        edits = [Edit('M', start, original.index(b'\n', start), ()), Edit('M', 0, 0 + len('theorem'), (), text='lemma')]
        edited = overlay(original, edits)
        line = edited.decode().split('\n').index('theorem β : C := by ∀ bad') + 1
        column = 'theorem β : C := by ∀ bad'.index('bad')
        offset = place(edited, line, column)
        self.assertEqual(edited[offset:offset + 3], b'bad')
        offset = original_place(original, edits, offset)
        self.assertEqual(original[offset:offset + 3], b'bad')
        self.assertIsNone(place(edited, 99, 0))

    def test_read_ignores_lemmas_that_were_only_tried(self):
        text = b'one\n  simp\n'
        data = ('[simp] Diagnostics\n  [simp] used theorems (max: 1, num: 2):\n    [simp] A.foo \u21a6 1\n    [simp] bar \u21a6 1\n'
                '  [simp] tried theorems (max: 1, num: 1):\n    [simp] A.other \u21a6 1, succeeded: 1\n'
                '  [reduction] unfolded declarations (max: 1, num: 1):\n    [reduction] A.def \u21a6 9\n')
        rows = [json.dumps(dict(data=data, pos=dict(line=2, column=2))), 'not JSON', json.dumps(dict(data='x', pos=None)),
                json.dumps(dict(data='unused variable', pos=dict(line=1, column=0)))]
        self.assertEqual(read(rows, text), [(6, {'A.foo', 'bar', 'A.def'})])

    def test_blame_only_looks_at_the_failing_commands(self):
        commands = [dict(start=0, end=10), dict(start=10, end=20), dict(start=20, end=30)]
        uses = [(2, {'foo'}), (12, {'bar', 'Nat.add'}), (15, {'baz'}), (25, {'foo'})]
        names = {1: ['A.B.foo'], 2: ['A.bar'], 3: ['A.baz'], 4: ['A.Bbar']}
        self.assertEqual(blame([14], uses, commands, names, {1, 2, 3, 4}), [{2, 3}])
        self.assertEqual(blame([14, 1, 11], uses, commands, names, {1, 3}), [{1}, {3}])
        self.assertEqual(blame([14, 99], uses, commands, names, {4}), [])

    def rebuild(self, needed, used, *, universe=frozenset({0})):
        """Try 1 to 15 on top of 0. A build fails in the files whose lemmas are missing."""
        from .build_recovery import put_back_used
        everything = set(universe) | set(range(1, 16))
        trials = []
        def attempt(ids):
            failed = next((sorted({needed[i] for i in ids if needed.get(i) == f}) for f in ('A', 'B') if f in {needed.get(i) for i in ids}), [])
            trials.append(dict(command_ids=sorted(ids), passed=not failed, failed_files=failed))
            return not failed
        self.assertFalse(attempt(everything))
        return put_back_used(everything, set(universe), set, trials, attempt, used), len(trials)

    def test_one_failed_build_is_enough_to_know_what_to_put_back(self):
        needed = {3: 'A', 7: 'A', 12: 'B'}
        def used(row, path, ids):
            return [{i} for i in sorted(ids) if needed.get(i) == path]
        # B is only built once A works.
        self.assertEqual(self.rebuild(needed, used), ({0, *range(1, 16)} - {3, 7, 12}, 3))
        self.assertEqual(self.rebuild(needed, lambda *_: []), (None, 1))

    def test_a_named_edit_needs_no_search(self):
        from .build_recovery import refine
        needed, trials = {3, 11}, []
        def build(ids):
            trials.append(dict(command_ids=sorted(ids), number=len(trials)+1, passed=not needed & ids,
                               failed_files=['F'] if needed & ids else [], errors={}))
            return trials[-1]['passed']
        units, by_file = [{i} for i in range(1, 16)], {'F': set(range(16))}
        def run(used):
            trials.clear()
            accepted, _ = refine(units, {0}, set, trials, build, {}, by_file, used)
            self.assertEqual(accepted, set(range(16)) - needed)
            return len(trials)
        self.assertEqual(run(lambda row, path, ids: [{i} for i in sorted(needed & ids)]), 2)
        # Several edits behind one error still end with the fewest put back.
        self.assertLess(run(lambda row, path, ids: [s for s in [{2, 3, 11} & ids] if s]), run(None))


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'opt-in native pipeline')
class NativeHiddenUsesTests(unittest.TestCase):
    def test_lean_names_the_simp_lemma_that_a_proof_needs(self):
        from .adapter import PIN
        root = Path(tempfile.mkdtemp(prefix='hidden-')).resolve(); source = root/'input'; (source/'App').mkdir(parents=True)
        lemmas = ''.join(f'@[simp] theorem wrap{i}_get (n : Nat) : (wrap{i} n).get = n := rfl\n' for i in range(12))
        defs = ''.join(f'def wrap{i} (n : Nat) : Box := ⟨n⟩\n' for i in range(12))
        for path, text in {
                'lean-toolchain': os.getenv('STAGE1_FIXTURE_PIN', PIN) + '\n',
                'lakefile.toml': 'name = "app"\ndefaultTargets = ["App"]\n[[lean_lib]]\nname = "App"\nglobs = ["App.+"]\n',
                'App/Base.lean': 'structure Box where\n  get : Nat\n' + defs + lemmas,
                'App/Main.lean': 'import App.Base\ntheorem main : (wrap4 3).get = 3 := by simp\n'
                                 'theorem all : [' + ', '.join(f'(wrap{i} 0).get' for i in range(12)) + '].length = 12 := rfl\n'}.items():
            (source/path).write_text(text)
        run = subprocess.run([sys.executable, '-B', '-m', V01, 'trim', str(source), '--target', 'main', '--target', 'all', '--out', str(root/'out'),
                              '--jobs', '1', '--memory-gib', '6', '--max-seconds', '1500', '--quick'], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        text = (root/'out/App/Base.lean').read_text()
        self.assertEqual([i for i in range(12) if f'wrap{i}_get' in text], [4])
        passes = root/'out.proof-reducer/passes'
        trials = json.loads(next(passes.glob('merged-candidate-*/source-build-trials.json')).read_text())
        self.assertEqual([t['passed'] for t in trials], [False, True])
        recovery = json.loads(next(passes.glob('merged-candidate-*/batch-recovery.json')).read_text())
        self.assertEqual({k: recovery['optional'][k] for k in ('tried', 'builds', 'removed')}, dict(tried=12, builds=2, removed=11))
