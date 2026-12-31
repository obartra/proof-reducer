"""The CI must run every test, and must not report success without a result."""
import importlib.util
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / '.github/workflows'


def script(name):
    spec = importlib.util.spec_from_file_location('ci_' + name, ROOT / f'.github/ci/{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def names(selectors, runner):
    return {case.id() for case in runner.cases(unittest.defaultTestLoader.loadTestsFromNames(selectors))}


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.runner = script('run_tests')
        self.native = names(self.runner.NATIVE, self.runner)
        self.workflow = (WORKFLOWS / 'stage1-fixtures.yml').read_text()

    def test_every_test_runs_in_some_job(self):
        everything = names(['stage1.fixture', *('stage1.' + p.stem for p in (ROOT / 'stage1').glob('test_*.py'))], self.runner)
        selected = set(self.native)
        for file in WORKFLOWS.glob('*.yml'):
            commands = re.findall(r'run_tests\.py((?:\s+(?:--?[\w-]+|stage1\.[\w.]+))+)', file.read_text())
            for command in commands:
                selected |= names(re.findall(r'stage1\.[\w.]+', command), self.runner)
        self.assertEqual(everything - selected, set())

    def test_mathlib_is_checked_for_every_version_that_needs_it(self):
        from .adapter import COMPILERS, replays_fresh
        listed = dict(re.findall(r'"(4\.[\w.-]+)": "([0-9a-f]{64})"', (WORKFLOWS / 'check-mathlib.yml').read_text()))
        tested = dict(re.findall(r"version: '?(4\.[^'\s]+)'?\n\s+sha256: ([0-9a-f]{64})", self.workflow))
        wanted = {pin.split(':v')[1] for pin in COMPILERS if replays_fresh(pin)}
        self.assertEqual(listed, {v: tested[v] for v in wanted})

    def test_ci_parts_split_one_list_of_tests(self):
        """A test that no part selects would never run."""
        shared = (WORKFLOWS / 'stage1-native.yml').read_text()
        self.assertIn("--required --native --jobs ${{ inputs.jobs }}\n"
                      '          --shard ${{ matrix.part }}/${{ strategy.job-total }}', shared)
        self.assertIn('stage1.test_merged.NativeMergedTests', self.runner.NATIVE)
        lists = [json.loads(row) for row in re.findall(r"parts: .*'(\[.*?\])'", self.workflow)]
        self.assertEqual(len(lists), self.workflow.count('uses: ./.github/workflows/stage1-native.yml'))
        for parts in lists:
            self.assertEqual(parts, list(range(1, len(parts) + 1)))
            for part in parts:
                self.assertIn(f'part-{part}: ${{{{ matrix.part == {part} && steps.tests.outputs.passed', shared)
        for pin in ('leanprover/lean4:v4.32.0', 'leanprover/lean4:v4.37.1'):
            with patch.dict(os.environ, STAGE1_FIXTURE_PIN=pin):
                seconds = self.runner.expected_seconds()
            for total in {len(parts) for parts in lists}:
                split = [self.runner.shard(self.native, f'{part}/{total}', seconds) for part in range(1, total + 1)]
                self.assertEqual(sorted(name for part in split for name in part), sorted(self.native))
                self.assertTrue(all(split))

    def test_every_supported_version_runs_every_test(self):
        from .adapter import COMPILERS
        rows = re.findall(r"version: '([\w.-]+)'\n +sha256: \w{64}\n +parts: '\[[\d, ]+\]'\n +jobs: \d\n", self.workflow)
        self.assertEqual(sorted(rows), sorted(spec.version for spec in COMPILERS.values()))
        for version in rows:
            self.assertIn(f'name: Lean {version} kernel\n', self.workflow)

    def test_only_the_tests_share_a_check_of_the_core_library(self):
        files = [p.name for p in (ROOT / 'stage1').glob('*.py') if 'STAGE1_SHARED_REPLAY' in p.read_text()]
        self.assertEqual(sorted(files), ['shared_replay.py', 'test_ci.py'])
        for name in ('v01', 'cli', 'adapter', 'checked_modules', '__main__'):
            self.assertNotIn('shared_replay', (ROOT / f'stage1/{name}.py').read_text())

    def test_known_times_belong_to_existing_tests(self):
        rows = json.loads((ROOT / '.github/ci/timings.json').read_text())
        self.assertEqual(set(rows) - self.native, set())


class ParallelRunTests(unittest.TestCase):
    def run_module(self, source, *tests):
        runner = script('run_tests')
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            Path(folder, 'ci_sample.py').write_text('import os, unittest\nclass T(unittest.TestCase):\n' + source)
            with patch.dict(os.environ, PYTHONPATH=folder):
                return runner.run_apart(['ci_sample.T.' + test for test in tests], 2, lambda name: 5)

    def test_results_from_every_process_count(self):
        good = '    def test_a(self): pass\n    def test_b(self): self.skipTest("later")\n'
        result = self.run_module(good, 'test_a', 'test_b')
        self.assertTrue(result['passed'])
        self.assertEqual(result['run'], 2)
        self.assertEqual(result['skipped'], [['ci_sample.T.test_b', 'later']])
        self.assertEqual({row['test'] for row in result['timings']}, {'ci_sample.T.test_a', 'ci_sample.T.test_b'})

    def test_a_failed_missing_or_stopped_test_fails_the_run(self):
        good = '    def test_a(self): pass\n'
        for bad in ('    def test_b(self): self.fail()\n', '    def test_b(self): os._exit(0)\n', ''):
            self.assertFalse(self.run_module(good + bad, 'test_a', 'test_b')['passed'], bad)


class ChangedFilesTests(unittest.TestCase):
    def test_only_documents_skip_the_native_tests(self):
        needed = script('changes').needed
        self.assertEqual(needed(['docs/GATE.md', 'CHANGELOG.md', 'site-proposal/portal.py']), dict(native=False, readme=False))
        self.assertEqual(needed(['README.md']), dict(native=False, readme=True))
        for files in ([], ['README.md', 'stage1/v01.py'], ['stage1/Native.lean'], ['pyproject.toml'], ['proof-reducer'],
                      ['.github/ci/run_tests.py'], ['.github/ci/changes.py'], ['.github/workflows/stage1-native.yml'],
                      ['certificates/cases.py'], ['new-file.txt']):
            self.assertEqual(needed(files), dict(native=True, readme=True), files)
