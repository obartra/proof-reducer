import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from stage1.cli import main
from stage1.split import Project, git_patch

TOOLCHAIN = os.getenv('STAGE1_FIXTURE_PIN', 'leanprover/lean4:v4.34.1')
LAKEFILE = 'name = "app"\ndefaultTargets = ["App"]\n\n[[lean_lib]]\nname = "App"\nglobs = ["App.+"]\n'
FILES = {
    'App/Small.lean': 'module\n\npublic section\n\nnamespace App.Small\n\n'
        'theorem step : 1 + 1 = 2 := rfl\n\nend App.Small\n',
    'App/Middle.lean': 'module\n\npublic import App.Small\n\npublic section\n\nnamespace App\n\n'
        'def Goal : Prop := 1 + 1 = 2\n\ntheorem Goal.assembly (h : 1 + 1 = 2) : Goal := by\n'
        '  unfold Goal\n  exact h\n\nend App\n',
    'App/Huge.lean': 'module\n\npublic import App.Heavy\n\npublic section\n\nnamespace App.Huge\n\n'
        'theorem result : 2 + 2 = 4 := App.Heavy.result\n\nend App.Huge\n',
    'App/Heavy.lean': 'module\n\npublic section\n\nnamespace App.Heavy\n\n'
        'theorem result : 2 + 2 = 4 := rfl\n\nend App.Heavy\n',
    'App/Hub.lean': 'module\n\npublic import App.Middle\nimport App.Small\npublic import App.Huge\n\n'
        'public section\n\n/-- Unrelated. -/\ntheorem App.Other.assembled : 2 + 2 = 4 :=\n'
        '  App.Huge.result\n\ntheorem App.Goal.assembled : App.Goal :=\n'
        '  App.Goal.assembly App.Small.step\n\n'
        'theorem App.Both.assembled : App.Goal ∧ 2 + 2 = 4 :=\n'
        '  ⟨App.Goal.assembled, App.Other.assembled⟩\n',
    'App/Main.lean': 'module\n\npublic import App.Middle\nimport App.Hub\n\npublic section\n\n'
        'namespace App\n\n/-- The target. App.Other.assembled is only mentioned here. -/\n'
        'theorem main : Goal := Goal.assembled\n\nend App\n',
    'App/All.lean': 'module\n\npublic import App.Hub\n\npublic section\n\nnamespace App\n\n'
        'theorem all : Goal ∧ 2 + 2 = 4 := Both.assembled\n\nend App\n',
}


def write(root, files=FILES):
    for name, text in files.items():
        path = Path(root, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def git(root, *args):
    return subprocess.run(['git', '-c', 'user.name=T', '-c', 'user.email=t@example.org', *args],
                          cwd=root, check=True, capture_output=True, text=True).stdout


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(['split', *map(str, args)])
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue(), err.getvalue()


class SplitTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        self.root = self.top / 'repo' / 'lean'
        write(self.root)
        git(self.top / 'repo', 'init', '-q')
        git(self.top / 'repo', 'add', '-A')
        git(self.top / 'repo', 'commit', '-qm', 'x')

    def project(self, module='App.Main'):
        return Project(self.root, module).reduce()

    def test_drops_what_only_other_theorems_need(self):
        project = self.project()
        self.assertEqual(set(project.connectors), {'App.Hub'})
        self.assertEqual(project.kept['App.Hub'], {'App.Goal.assembled'})
        self.assertEqual(project.modules, {'App.Main', 'App.Hub', 'App.Middle', 'App.Small'})
        self.assertEqual(project.unresolved, [])

    def test_keeps_everything_that_a_theorem_reaches(self):
        project = self.project('App.All')
        self.assertEqual(len(project.kept['App.Hub']), 3)
        self.assertIn('App.Heavy', project.modules)

    def test_statement_imports_stay_public(self):
        files = dict(self.project().split('Core'))
        self.assertIn('public import App.Middle\n', files['App.Hub.Core'])
        self.assertNotIn('App.Huge', files['App.Hub.Core'])

    def test_original_connector_reexports_the_moved_theorems(self):
        files = dict(self.project().split('Core'))
        self.assertIn('public import App.Hub.Core\n', files['App.Hub'])
        self.assertNotIn('theorem App.Goal.assembled', files['App.Hub'])
        self.assertIn('theorem App.Other.assembled', files['App.Hub'])
        self.assertIn('import App.Hub.Core\n', files['App.Main'])
        self.assertNotIn('App.All', files)

    def test_file_with_definitions_is_not_a_connector(self):
        path = self.root / 'App/Hub.lean'
        path.write_text(path.read_text() + '\ndef App.extra : Nat := 0\n')
        project = self.project()
        self.assertEqual(project.connectors, {})
        self.assertEqual(project.modules, set(project.raw))

    def test_universe_arguments_do_not_hide_a_reference(self):
        path = self.root / 'App/Hub.lean'
        path.write_text(path.read_text().replace('App.Goal.assembly App', '@App.Goal.assembly.{} App'))
        self.assertIn('App.Middle', self.project().needed['App.Hub'])

    def test_result_does_not_depend_on_set_order(self):
        script = ('import sys;from stage1.split import *;'
                  'sys.stdout.buffer.write(git_patch(Project(sys.argv[1],"App.Main").reduce(),"Core"))')
        results = {subprocess.run(['python3', '-c', script, str(self.root)], check=True,
                                  capture_output=True, env={**os.environ, 'PYTHONHASHSEED': str(n)}).stdout
                   for n in range(4)}
        self.assertEqual(len(results), 1)

    def test_patch_applies_from_the_repository_root(self):
        patch = self.top / 'split.patch'
        code, out, err = run(self.root, '--module', 'App.Main', '--patch', patch)
        self.assertEqual((code, err), (0, ''))
        self.assertIn('Project files imported: 6 -> 4', out)
        self.assertIn('Nothing has been built or checked', out)
        repo = self.top / 'repo'
        self.assertEqual(git(repo, 'status', '--porcelain'), '')
        git(repo, 'apply', str(patch))
        self.assertEqual(len(Project(self.root, 'App.Main').raw), 4)
        self.assertEqual(len(Project(self.root, 'App.All').raw), 7)

    def test_preview_writes_nothing(self):
        code, out, _ = run(self.root, '--module', 'App.Main')
        self.assertEqual(code, 0)
        self.assertNotIn('Wrote', out)
        self.assertEqual(git(self.top / 'repo', 'status', '--porcelain'), '')

    def test_nothing_to_split(self):
        patch = self.top / 'split.patch'
        code, out, _ = run(self.root, '--module', 'App.All', '--patch', patch)
        self.assertEqual(code, 0)
        self.assertIn("wouldn't remove any files", out)
        self.assertFalse(patch.exists())

    def test_errors_are_short(self):
        patch = self.top / 'split.patch'
        code, _, err = run(self.root, '--module', 'App.Missing')
        self.assertEqual(code, 1)
        self.assertIn('module App.Missing not found', err)
        write(self.root, {'App/Hub/Core.lean': ''})
        code, _, err = run(self.root, '--module', 'App.Main', '--patch', patch)
        self.assertEqual(code, 1)
        self.assertIn('App.Hub.Core already exists', err)
        self.assertFalse(patch.exists())
        patch.write_text('')
        self.assertEqual(run(self.root, '--module', 'App.Main', '--patch', patch)[0], 2)

    def test_overview_lists_every_command(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(['--help']), 0)
        for command in ('split', 'report', 'trim'):
            self.assertIn(f'  {command} ', out.getvalue())


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1' and shutil.which('lake'),
                     'opt-in native split')
class NativeSplitTests(unittest.TestCase):
    def test_lean_accepts_the_patched_project(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder, 'repo')
            write(root, {**FILES, 'lakefile.toml': LAKEFILE, 'lean-toolchain': TOOLCHAIN + '\n',
                         '.gitignore': '.lake/\n/lake-manifest.json\n'})
            git(folder, 'init', '-q', 'repo')
            Path(folder, 'split.patch').write_bytes(git_patch(Project(root, 'App.Main').reduce(), 'Core'))
            git(root, 'apply', str(Path(folder, 'split.patch')))

            def lake(*args):
                done = subprocess.run(['lake', *args], cwd=root, capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                return done.stdout
            lake('build', 'App.Main')
            built = {p.stem for p in (root / '.lake/build/lib/lean').rglob('*.olean')}
            self.assertNotIn('Heavy', built)
            lake('build')
            Path(root, 'Check.lean').write_text(
                'import App.Main\nimport App.All\nexample : 1 + 1 = 2 := App.main\n'
                'example : 1 + 1 = 2 ∧ 2 + 2 = 4 := App.all\n#print axioms App.main\n')
            self.assertIn("'App.main' does not depend on any axioms", lake('env', 'lean', 'Check.lean'))


if __name__ == '__main__':
    unittest.main()
