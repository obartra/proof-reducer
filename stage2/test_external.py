# Release export: machine-specific locations replaced with home/environment expressions.
import json, os, pathlib, plistlib, subprocess, sys, tempfile, unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from stage1.volume_guard import VolumeGuard, VolumeUnavailable
from stage2 import paths

class ExternalVolumeTests(unittest.TestCase):

    def policy(self):
        p = VolumeGuard.__new__(VolumeGuard)
        p.mount = Mock()
        p.mount.stat.return_value = SimpleNamespace(st_dev=2)
        p.mount.parent.stat.return_value = SimpleNamespace(st_dev=1)
        p.mount.is_symlink.return_value = False
        p.uuid = 'expected'
        p.device = 2
        p.last_info = 0
        p.external_floor = 60000000000
        p.internal_floor = 15000000000
        p.reserve = 11000000000
        p.minimum_internal_free = None
        return p

    def test_disconnect_cannot_become_an_internal_directory_or_new_device(self):
        p = self.policy()
        p.mount.stat.return_value = SimpleNamespace(st_dev=1)
        with self.assertRaises(VolumeUnavailable):
            p.check_identity()
        p.mount.stat.return_value = SimpleNamespace(st_dev=3)
        with self.assertRaises(VolumeUnavailable):
            p.check_identity()

    def test_uuid_and_ownership_are_mandatory(self):
        p = self.policy()
        for uuid, owners in [('wrong', True), ('expected', False)]:
            response = SimpleNamespace(returncode=0, stdout=plistlib.dumps(dict(VolumeUUID=uuid, MountPoint=str(p.mount), GlobalPermissionsEnabled=owners)))
            with patch('stage1.volume_guard.subprocess.run', return_value=response) as query:
                with self.assertRaises(VolumeUnavailable):
                    p.check_identity(force=True)
            self.assertEqual(query.call_args.args[0][0], '/usr/sbin/diskutil')

    def test_external_sixty_gb_and_internal_fifteen_gb_are_separate(self):
        p = self.policy()
        p.check_identity = Mock()
        for external, internal, passes in [(72000000000, 51000000000, True), (70000000000, 51000000000, False), (600000000000, 9255000000, False), (600000000000, 25000000000, False)]:
            with patch('stage1.volume_guard.shutil.disk_usage', side_effect=[SimpleNamespace(free=external), SimpleNamespace(free=internal)]):
                if passes:
                    self.assertEqual(p.check(), external)
                else:
                    with self.assertRaises(VolumeUnavailable):
                        p.check()
        with patch('stage1.volume_guard.shutil.disk_usage', side_effect=[SimpleNamespace(free=72000000000), SimpleNamespace(free=51000000000)]):
            with self.assertRaises(VolumeUnavailable):
                p.check(need=2000000000)

    def test_location_view_never_rewrites_statement_literals(self):
        old = str(__import__('pathlib').Path.home()) + '/stage1-runs/baseline'
        new = str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs/baseline'
        raw = {'root': old, 'source': old + '/F.lean', 'statements': {'target': {'name': old, 'type': old, 'axioms': [old]}}}
        with patch.dict('os.environ', {'STAGE2_STAGE1_ROOT': str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs'}):
            view = paths.location_view(raw)
        self.assertEqual(view['root'], new)
        self.assertEqual(view['source'], new + '/F.lean')
        self.assertEqual(view['statements'], raw['statements'])

    def test_approved_alias_selects_drive_without_testing_target_existence(self):
        with tempfile.TemporaryDirectory() as folder:
            alias = pathlib.Path(folder) / 'stage1-runs'
            alias.symlink_to(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs')
            with patch.dict('os.environ', {}, clear=True), patch.object(pathlib.Path, 'exists', side_effect=AssertionError('must not fall back when target is absent')):
                self.assertEqual(paths.configure_external(alias, activate=False), str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')))
                self.assertNotIn('STAGE1_EXTERNAL_VOLUME', os.environ)
                self.assertEqual(paths.configure_external(alias), str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')))
                self.assertEqual(__import__('os').environ['STAGE1_EXTERNAL_UUID'], 'D0DCBEDE-E931-47B9-8A61-95E5E535EC06')
            alias.unlink()
            alias.symlink_to('/another/project')
            with patch.dict('os.environ', {}, clear=True):
                self.assertIsNone(paths.configure_external(alias))

    def test_launch_rejects_internal_mount_replacement_before_creating_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            runs = root / 'runs'
            runs.mkdir()
            env = dict(os.environ, STAGE1_EXTERNAL_VOLUME=str(root), STAGE1_EXTERNAL_UUID='expected', STAGE2_RUN_ROOT=str(runs), PYTHONDONTWRITEBYTECODE='1')
            env.pop('STAGE2_DEADLINE_UTC', None)
            result = subprocess.run([sys.executable, '-B', '-m', 'stage2.launch', 'nonvanishing', 'test-unmounted'], cwd=pathlib.Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('external mount is absent or replaced', result.stderr)
            self.assertEqual(list(runs.iterdir()), [])

    def test_fold_repair_preserves_published_wrappers(self):
        from stage2.triage import recovery
        wrapper = dict(kind='wrapper', lemma=9, name='alias', path='F.lean', deletion_start=0, deletion_end=5, references=[dict(path='F.lean', start=8, end=9, replacement='callee')])
        fold = dict(kind='fold', lemma=1, user=0, name='helper', path='F.lean', form='instantiated have', deletion_start=20, deletion_end=30, use_start=50, use_end=51, replacement='proof')
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            trial = root / 'trial'
            (trial / 'candidate').mkdir(parents=True)
            (trial / 'candidate/F.lean').write_text('x' * 100 + '\n')
            log = root / 'build.log'
            log.write_text('error: F.lean:1:39: proof failed\n')

            def load(path):
                if path.name == 'source-plan.json':
                    return {'changes': [wrapper, fold]}
                if path.name == 'intermediate.json':
                    return {'commands': [dict(start=35, end=80)]}
                if path.name == 'proposals.json':
                    return {'proposals': []}
                raise AssertionError(path)
            with patch('stage2.triage.load', side_effect=load), patch('stage2.triage.G', root), patch('stage2.triage.M', root):
                result = recovery('p', trial, logs=[log])
            self.assertEqual(result['plans'], [wrapper])
            self.assertEqual(result['suspects'], [1])
            self.assertEqual(result['restored'][0]['lemma'], 1)
if __name__ == '__main__':
    unittest.main()
