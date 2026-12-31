"""Quick runs check only the result, and say so."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from .shared_replay import V01


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'opt-in native pipeline')
class NativeQuickTests(unittest.TestCase):
    def setUp(self):
        from .adapter import PIN
        self.root = Path(tempfile.mkdtemp(prefix='quick-')).resolve(); self.source = self.root/'input'; (self.source/'App').mkdir(parents=True)
        for path, text in {
                'lean-toolchain': os.getenv('STAGE1_FIXTURE_PIN', PIN) + '\n',
                'lakefile.toml': 'name = "app"\ndefaultTargets = ["App"]\n[[lean_lib]]\nname = "App"\nglobs = ["App.+"]\n',
                'App/Base.lean': 'def f (n : Nat) : Nat := n + 1\ntheorem unused : f 1 = 2 := rfl\n',
                'App/Left.lean': 'import App.Base\ntheorem left (n : Nat) : f n = n + 1 := rfl\ntheorem spareLeft : True := .intro\n',
                'App/Right.lean': 'import App.Base\ntheorem right : ∃ n, f n = 3 := ⟨2, rfl⟩\n'}.items():
            (self.source/path).write_text(text)

    def trim(self, out, *extra, targets=('left', 'right'), code=0):
        run = subprocess.run([sys.executable, '-B', '-m', V01, 'trim', str(self.source), *(x for t in targets for x in ('--target', t)),
                              '--out', str(self.root/out), '--jobs', '1', '--memory-gib', '6', '--max-seconds', '1500', *extra],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def gate(self, out, phase):
        state = self.root/(out + '.proof-reducer')
        return json.loads((Path(json.loads((state/'checkpoint.json').read_text())['passes'][phase]['path'])/'gate.json').read_text())

    def test_quick_checks_the_result_and_is_not_a_full_baseline(self):
        from .adapter import replays_fresh
        out = self.trim('quick', '--quick')
        self.assertIn('own proofs were not checked', out)
        for name in ('unused', 'spareLeft'):
            self.assertNotIn(name, ''.join(p.read_text() for p in (self.root/'quick/App').iterdir()))
        original, result = self.gate('quick', 'baseline'), self.gate('quick', 'merged-candidate')
        self.assertEqual((original['tier'], original['kernel_replay'], original['original_proofs_checked']), ('quick', [], False))
        report = json.loads((self.root/'quick/report.json').read_text())
        self.assertEqual(report['gate_tier'], 'quick')
        self.assertIn('quick run', (self.root/'quick/report.md').read_text())
        if replays_fresh(result['versions']['pin']):
            self.assertTrue(result['kernel_replay'] and result['dependency_identity']['passed'])
            # Lean checks the project's own modules. A public run checked the ones that it imports.
            self.assertEqual(result['tier'], 'quick')
            self.assertFalse([r for r in result['kernel_replay'] if '--fresh' in r['replay']['argv']])
            self.assertGreater(result['dependencies']['modules'], 0)
            self.assertEqual((result['dependencies']['checked'], result['dependencies']['trusted']), (result['dependencies']['modules'], {}))
            self.assertIn('All of them match the files that Lean checked', (self.root/'quick/report.md').read_text())
            self.trim('recheck', '--quick', '--recheck-dependencies')
            again = self.gate('recheck', 'merged-candidate')
            self.assertIsNone(again.get('dependencies'))
            self.assertTrue([r for r in again['kernel_replay'] if '--fresh' in r['replay']['argv']])
        else:
            self.assertEqual((result['tier'], result['nanoda']['status'], result['comparator']['status']), ('quick', 'pass', 'not run'))
            self.assertEqual(result['nanoda']['receipts'][0]['statements']['targets'], ['left', 'right'])
        # A full run can't build on an original that nobody checked.
        baseline = json.loads((self.root/'quick.proof-reducer/checkpoint.json').read_text())['passes']['baseline']['path']
        self.assertIn("didn't check this original project", self.trim('full', '--baseline-from', baseline, code=1))

    def test_comparator_decides_if_nanoda_does_not_accept(self):
        from .adapter import replays_fresh
        # nanoda cannot read the result here. Lean's Comparator still accepts it.
        unreadable = ('real = adapter.atomic\n'
                      'adapter.atomic = lambda p, d: real(p, dict(d, export_file_path="/missing") if "export_file_path" in d else d)\n')
        self.patched('second', unreadable, 'left')
        result = self.gate('second', 'merged-candidate')
        if not replays_fresh(result['versions']['pin']):
            self.assertEqual((result['nanoda']['status'], result['comparator']['status']), ('not accepted', 'pass'))
            # Comparator ignores the value of a definition, so Lean's own kernel is next there.
            self.patched('third', unreadable, 'f', 'left')
            result = self.gate('third', 'merged-candidate')
            self.assertEqual((result['nanoda']['status'], result['comparator']['status']), ('not accepted', 'not run'))
            self.assertEqual(result['kernel_replay'][0]['targets'], ['f', 'left'])
            report = json.loads((self.root/'third/report.json').read_text())
            self.assertEqual(report['gate_tier'], 'quick')

    def patched(self, name, patch, *targets):
        code = f'import runpy, sys\nfrom stage1 import adapter, export_statements\n{patch}runpy.run_module({V01!r}, run_name="__main__")'
        run = subprocess.run([sys.executable, '-B', '-c', code, 'trim', str(self.source), *[a for t in targets for a in ('--target', t)], '--quick',
                              '--out', str(self.root/name), '--jobs', '1', '--memory-gib', '6', '--max-seconds', '1500'], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_a_definition_target_has_to_keep_its_value(self):
        from .adapter import replays_fresh
        self.trim('definition', '--quick', targets=('f', 'left'))
        result = self.gate('definition', 'merged-candidate')
        fresh = replays_fresh(result['versions']['pin'])
        if not fresh:
            self.assertEqual((result['tier'], result['nanoda']['status']), ('quick', 'pass'))
            self.assertEqual(result['nanoda']['receipts'][0]['statements']['targets'], ['f', 'left'])
        # The full comparison decides if the two exports look different.
        self.patched('full', 'def differ(*_):\n    raise export_statements.StatementsDiffer("differ")\nexport_statements.compare = differ\n', 'f', 'left')
        result = self.gate('full', 'merged-candidate')
        self.assertEqual(result['tier'], 'quick' if fresh else 'kernel')
        self.assertTrue(result['dependency_identity']['passed'] and result['kernel_replay'])

    def test_a_comparator_file_with_definitions(self):
        for path, text in {
                'lakefile.toml': (self.source/'lakefile.toml').read_text() + '[[lean_lib]]\nname = "Challenge"\n',
                'Challenge.lean': 'def f (n : Nat) : Nat := n + 1\ntheorem left (n : Nat) : f n = n + 1 := sorry\n',
                'comparator.json': json.dumps(dict(challenge_module='Challenge', solution_module='App.Left', theorem_names=['left'],
                                                   definition_names=['f'], permitted_axioms=[]))}.items():
            (self.source/path).write_text(text)
        self.assertIn('Keeping the 2 results in comparator.json', self.trim('both', '--quick', targets=()))
        self.assertTrue(self.gate('both', 'merged-candidate')['passed'])
        self.assertNotIn('unused', (self.root/'both/App/Base.lean').read_text())
        self.assertIn('sorry', (self.root/'both/Challenge.lean').read_text())


if __name__ == '__main__':
    unittest.main()
