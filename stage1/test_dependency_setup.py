"""Dependency setup must keep locked revisions and bind every source change."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from .dependency_helpers import source_check
from .dependency_setup import package_state, prepare, verify
from .shared_replay import V01


class DependencySetupTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.top = Path(holder.name).resolve()
        self.source, self.root = self.top/'source', self.top/'root'
        self.dep = self.root/'.lake/packages/dep'
        self.source.mkdir()
        self.dep.mkdir(parents=True)
        self.git('init', '-q')
        (self.dep/'Dep.lean').write_text('theorem a : True := trivial\n')
        (self.dep/'.gitignore').write_text('*.log\n')
        self.git('add', '-A')
        self.git('commit', '-qm', 'Input')
        rev = self.git('rev-parse', 'HEAD')
        self.lock = dict(version='1.2.0', packagesDir='.lake/packages', packages=[
            dict(name='dep', type='git', url='file:///dep', rev=rev, subDir=None, inputRev='main')])
        for folder in (self.source, self.root):
            (folder/'lake-manifest.json').write_text(json.dumps(self.lock))
            (folder/'App.lean').write_text('import Dep\n')
        self.files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.source.iterdir()}
        self.updates = 0

    def git(self, *args):
        return subprocess.check_output(['git', '-c', 'user.name=T', '-c', 'user.email=t@example.org', *args],
                                       cwd=self.dep, text=True).strip()

    def run_setup(self, action):
        test = self

        class Adapter:
            def run(self, root, label, *args):
                test.updates += 1
                test.assertEqual(args, ('--keep-toolchain', 'update'))
                action()
        return prepare(self.root, self.source, self.files, Adapter(), self.top/'receipt.json')

    def rewrite(self, **change):
        value = json.loads(json.dumps(self.lock))
        value['packages'][0].update(change)
        (self.root/'lake-manifest.json').write_text(json.dumps(value, indent=4))

    def test_patch_is_recorded_and_input_lock_restored(self):
        def patch():
            self.rewrite(inputRev='other')
            (self.dep/'Dep.lean').write_text('theorem a : True := by trivial\n')
            (self.dep/'New.lean').write_text('theorem b : True := trivial\n')
            (self.dep/'.lake').mkdir()
            (self.dep/'.lake/out').write_text('compiled')
        value = self.run_setup(patch)
        self.assertEqual([n for n, _ in value['packages'][0]['added']], ['New.lean'])
        self.assertEqual((self.root/'lake-manifest.json').read_bytes(), (self.source/'lake-manifest.json').read_bytes())
        identity = dict(dependency_setup=value['sha256'])
        self.assertEqual(verify(self.root, identity)['changed_packages'], ['dep'])
        self.run_setup(lambda: self.fail('a resumed run must not update again'))
        self.assertEqual(self.updates, 1)
        for name, text in [('Dep.lean', 'axiom a : True\n'), ('New.lean', 'axiom b : True\n'), ('More.lean', '')]:
            with self.subTest(name):
                file = self.dep/name
                old = file.read_bytes() if file.exists() else None
                file.write_text(text)
                with self.assertRaisesRegex(ValueError, 'differ from the original project'):
                    verify(self.root, identity)
                with self.assertRaisesRegex(ValueError, 'Start a new run'):
                    self.run_setup(lambda: None)
                file.unlink() if old is None else file.write_bytes(old)
        self.assertTrue(verify(self.root, identity)['passed'])

    def test_locked_dependencies_must_not_move(self):
        for change in (dict(rev='0'*40), dict(url='file:///other'), dict(subDir='x'), dict(name='renamed')):
            with self.subTest(change), self.assertRaisesRegex(ValueError, 'changed locked dependencies'):
                self.run_setup(lambda: self.rewrite(**change))

    def test_hook_commits_are_rejected(self):
        def commit():
            (self.dep/'Dep.lean').write_text('axiom a : True\n')
            self.git('commit', '-qam', 'Moved')
        with self.assertRaisesRegex(ValueError, 'not its locked revision'):
            self.run_setup(commit)

    def test_project_files_must_not_change(self):
        with self.assertRaisesRegex(ValueError, 'changed project files'):
            self.run_setup(lambda: (self.root/'App.lean').write_text('axiom bad : False\n'))

    def test_missing_checkout_is_not_read_from_the_enclosing_repository(self):
        other = self.root/'.lake/packages/plain'
        other.mkdir()
        self.lock['packages'].append(dict(name='plain', type='git', url='x', rev='0'*40))
        with self.assertRaisesRegex(ValueError, 'no Git checkout'):
            package_state(self.root, self.lock)

    def test_helper_sources_match_the_pin_or_the_recorded_setup(self):
        def patch():
            (self.dep/'Dep.lean').write_text('theorem a : True := by trivial\n')
            (self.dep/'New.lean').write_text('theorem b : True := trivial\n')
            (self.dep/'Hidden.log').write_text('ignored')
        rev = self.lock['packages'][0]['rev']
        clean = source_check(self.root, self.lock, None)
        self.assertTrue(clean('dep', self.dep, rev, self.dep/'Dep.lean'))
        setup = self.run_setup(patch)['sha256']
        for name, expected in [('Dep.lean', True), ('New.lean', True), ('Hidden.log', False)]:
            with self.subTest(name):
                self.assertFalse(clean('dep', self.dep, rev, self.dep/name))
                check = source_check(self.root, self.lock, setup)
                self.assertEqual(check('dep', self.dep, rev, self.dep/name), expected)
        (self.dep/'New.lean').write_text('axiom b : True\n')
        with self.assertRaisesRegex(ValueError, 'differ from the recorded lake update'):
            source_check(self.root, self.lock, setup)('dep', self.dep, rev, self.dep/'New.lean')

    def test_lock_file_is_required(self):
        del self.files['lake-manifest.json']
        with self.assertRaisesRegex(ValueError, 'needs a committed lake-manifest.json'):
            self.run_setup(lambda: None)

    def test_projects_without_setup_are_unchanged(self):
        self.assertIsNone(verify(self.root, {}))


class ReusedBuildTests(unittest.TestCase):
    def test_linked_packages_are_copied_and_the_input_stays_as_it_is(self):
        from .runtime import Runner
        from .v01 import reuse_project_build
        base = Path(tempfile.mkdtemp(prefix='reused-build-')).resolve()
        shared = base/'shared'; (shared/'dep/.lake/build').mkdir(parents=True)
        (shared/'dep/.lake/build/Dep.olean').write_text('compiled'); (shared/'dep/.lake/build/Dep.trace').write_text('trace')
        (shared/'dep/again').symlink_to('.lake')
        source = base/'source'; (source/'.lake/build').mkdir(parents=True); (source/'.lake/build/App.olean').write_text('own')
        (source/'.lake/packages').symlink_to(shared, target_is_directory=True)
        for own in (False, True):
            with self.subTest(own_build=own):
                root = base/f'copy-{own}'; root.mkdir(); (base/f'evidence-{own}').mkdir()
                reuse_project_build(source, root, Runner(base/f'evidence-{own}', 60), own_build=own)
                self.assertFalse((root/'.lake/packages').is_symlink())
                self.assertEqual((root/'.lake/packages/dep/again/build/Dep.olean').read_text(), 'compiled')
                self.assertEqual((root/'.lake/build/App.olean').exists(), own)
                # Lake can write the trace in place, so the copy needs its own.
                (root/'.lake/packages/dep/.lake/build/Dep.trace').write_text('changed')
                self.assertEqual((shared/'dep/.lake/build/Dep.trace').read_text(), 'trace')
                if own:
                    (root/'.lake/build/App.olean').write_text('changed')
                    self.assertEqual((source/'.lake/build/App.olean').read_text(), 'own')


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE') == '1', 'opt-in native dependency setup')
class NativeDependencySetupTests(unittest.TestCase):
    def update_hook_fixture(self, hook):
        """A locked project whose update hook adds a module to its dependency."""
        from .test_merged import NativeMergedTests
        root, source, git = NativeMergedTests.dependency_fixture(self)
        dep = root/'dep'
        (source/'lakefile.toml').unlink()
        (source/'lakefile.lean').write_text(
            'import Lake\nopen Lake DSL\npackage app\n'
            f'require dep from git "{dep.as_uri()}" @ "{git(dep,"rev-parse","HEAD")}"\n'
            '@[default_target] lean_lib App\n'
            'post_update pkg do\n'
            '  let some dep ← findPackageByName? `dep | error "missing dependency"\n' + hook)
        (source/'setup').mkdir()
        (source/'setup/Extra.txt').write_text('def Dep.extra (n : Nat) (_h : 0 < n) : Nat := n + 1\n')
        (source/'App.lean').write_text(
            'import Dep.Extra\n\n'
            # simp creates a helper theorem for the function that the hook adds.
            'theorem unused (a b : Nat) (h : a = b) (ha : 0 < a) (hb : 0 < b) :\n'
            '    Dep.extra a ha = Dep.extra b hb := by\n  simp [h]\n\n'
            'theorem target : Dep.extra 1 (by decide) = 2 := rfl\n')
        (source/'.gitignore').write_text('.lake/\n')
        subprocess.run(['lake','update'], cwd=source, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        git(source,'init','-q');git(source,'add','-A');git(source,'commit','-qm','Input')
        return root, source

    def hook_trim(self, root, source, name, *options):
        return subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target',
            '--profile','extract','--merged','--jobs','1','--memory-gib','8','--max-seconds','900',
            '--cache-dir',str(root/'cache'),'--out',str(root/name),*options], capture_output=True, text=True)

    ADD_MODULE = ('  IO.FS.writeFile (dep.dir / "Dep" / "Extra.lean") '
                  '(← IO.FS.readFile (pkg.dir / "setup" / "Extra.txt"))\n')

    def test_update_hook_changes_reach_every_gate(self):
        from .test_merged import NativeMergedTests
        root, source = self.update_hook_fixture(self.ADD_MODULE)
        plain = self.hook_trim(root, source, 'plain')
        self.assertNotEqual(plain.returncode, 0)
        self.assertFalse((root/'plain').exists())
        run = self.hook_trim(root, source, 'out', '--lake-update', '--emit-patches', str(root/'patches'))
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        NativeMergedTests.assert_fresh_gates(self, root/'out', patches=True, earlier_run=True)
        self.assertNotIn('unused', (root/'out/App.lean').read_text())
        # A copy of the result still finds the dependencies of this run.
        subprocess.run(['cp', '-R', str(root/'out')+'/.', str(root/'copied')], check=True)
        self.assertTrue((root/'copied/.lake/packages/dep/lakefile.toml').is_file() or (root/'copied/.lake/packages/dep/lakefile.lean').is_file())
        self.assertEqual((root/'out/lake-manifest.json').read_bytes(), (source/'lake-manifest.json').read_bytes())
        passes = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())['passes']
        receipts = [json.loads((Path(passes[p]['path'])/'gate.json').read_text())['dependency_setup']
                    for p in ('baseline','merged-candidate','patches')]
        self.assertEqual(receipts[0]['changed_packages'], ['dep'])
        self.assertEqual(receipts, [receipts[0]]*3)
        merged = json.loads((Path(passes['merged-candidate']['path'])/'gate.json').read_text())
        self.assertEqual([(e['key'], e['dependency_module']) for e in merged['dependency_helpers']],
                         [(['Dep','extra','congr_simp'], 'Dep.Extra')])
        # A retained baseline must have used the same setup.
        baseline = passes['baseline']['path']
        mixed = self.hook_trim(root, source, 'mixed', '--baseline-from', baseline)
        self.assertIn('--lake-update must match', mixed.stdout+mixed.stderr)
        warm = self.hook_trim(root, source, 'warm', '--baseline-from', baseline, '--lake-update')
        self.assertEqual(warm.returncode, 0, warm.stdout+warm.stderr)

    def test_stopped_baseline_resumes_with_a_higher_limit(self):
        root, source = self.update_hook_fixture(self.ADD_MODULE)
        git = lambda *a: subprocess.run(['git', '-c', 'user.name=T', '-c', 'user.email=t@example.org', *a],
                                        cwd=source, check=True, stdout=subprocess.DEVNULL)
        text = (source/'App.lean').read_text()
        (source/'App').mkdir(exist_ok=True)
        (source/'App/Slow.lean').write_text('import Dep.Extra\nimport Lean\nrun_cmd IO.sleep 60000\n')
        (source/'App.lean').write_text('import App.Slow\n' + text)
        git('add', '-A'); git('commit', '-qm', 'Slow module')
        first = self.hook_trim(root, source, 'out', '--lake-update', '--baseline-seconds', '45')
        self.assertNotEqual(first.returncode, 0)
        self.assertFalse((root/'out').exists())
        built = root/'out.proof-reducer/baseline-work/.lake/packages/dep/.lake/build/lib/lean/Dep/Extra.olean'
        before = built.stat().st_mtime_ns
        second = self.hook_trim(root, source, 'out', '--lake-update', '--resume', '--baseline-seconds', '30000')
        self.assertEqual(second.returncode, 0, second.stdout+second.stderr)
        self.assertEqual(built.stat().st_mtime_ns, before)
        self.assertNotIn('unused', (root/'out/App.lean').read_text())

    def test_update_hook_cannot_change_project_files(self):
        root, source = self.update_hook_fixture(
            self.ADD_MODULE + '  IO.FS.writeFile (pkg.dir / "Added.lean") "axiom bad : False\\n"\n')
        (source/'Added.lean').unlink()
        subprocess.run(['git','rm','-q','--cached','Added.lean'], cwd=source, check=True)
        run = self.hook_trim(root, source, 'out', '--lake-update')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('lake update changed project files', run.stdout+run.stderr)
