"""Bounded slow identity queries may retry; absent/replaced/invalid drives cannot."""
from pathlib import Path
from types import SimpleNamespace
import plistlib,subprocess,unittest
from unittest.mock import patch
from .volume_guard import VolumeGuard,VolumeUnavailable


class IdentityRetryTests(unittest.TestCase):
    def guard(self):
        g=object.__new__(VolumeGuard);g.mount=Path('/external');g.uuid='expected';g.device=42;g.last_info=0
        return g

    def reply(self,**changes):
        return SimpleNamespace(returncode=0,stdout=plistlib.dumps({'VolumeUUID':'expected','MountPoint':'/external','GlobalPermissionsEnabled':True,**changes}))

    def test_slow_query_requires_fresh_matching_reply_before_acceptance(self):
        g=self.guard()
        with patch.object(g,'mounted_device',return_value=42),patch('stage1.volume_guard.subprocess.run',side_effect=[subprocess.TimeoutExpired('diskutil',10),self.reply()])as run,patch('stage1.volume_guard.time.sleep')as sleep:
            g.check_identity(force=True)
        self.assertEqual([x.kwargs['timeout']for x in run.call_args_list],[10,20]);sleep.assert_called_once_with(0.5)
        self.assertEqual(len(g.last_identity_attempts),2);self.assertGreater(g.last_info,0)

    def test_real_disconnect_during_timeout_stops_without_retry(self):
        g=self.guard()
        with patch.object(g,'mounted_device',side_effect=[42,42,VolumeUnavailable('drive gone')]),patch('stage1.volume_guard.subprocess.run',side_effect=subprocess.TimeoutExpired('diskutil',10))as run,patch('stage1.volume_guard.time.sleep')as sleep:
            with self.assertRaisesRegex(VolumeUnavailable,'drive gone'):g.check_identity(force=True)
        self.assertEqual(run.call_count,1);sleep.assert_not_called();self.assertEqual(g.last_info,0)

    def test_two_timeouts_fail_closed_and_never_renew_cached_identity(self):
        g=self.guard()
        with patch.object(g,'mounted_device',return_value=42),patch('stage1.volume_guard.subprocess.run',side_effect=subprocess.TimeoutExpired('diskutil',10))as run,patch('stage1.volume_guard.time.sleep'):
            with self.assertRaisesRegex(VolumeUnavailable,'bounded retry'):g.check_identity(force=True)
        self.assertEqual(run.call_count,2);self.assertEqual(g.last_info,0)

    def test_wrong_uuid_ownership_or_malformed_success_is_not_retried(self):
        for reply in [self.reply(VolumeUUID='other'),self.reply(GlobalPermissionsEnabled=False),SimpleNamespace(returncode=0,stdout=b'not a plist')]:
            with self.subTest(reply=reply):
                g=self.guard()
                with patch.object(g,'mounted_device',return_value=42),patch('stage1.volume_guard.subprocess.run',return_value=reply)as run,patch('stage1.volume_guard.time.sleep')as sleep:
                    with self.assertRaises(VolumeUnavailable):g.check_identity(force=True)
                self.assertEqual(run.call_count,1);sleep.assert_not_called();self.assertEqual(g.last_info,0)

    def test_replacement_during_successful_reply_is_rejected(self):
        g=self.guard()
        with patch.object(g,'mounted_device',side_effect=[42,42,43]),patch('stage1.volume_guard.subprocess.run',return_value=self.reply()):
            with self.assertRaisesRegex(VolumeUnavailable,'changed'):g.check_identity(force=True)
        self.assertEqual(g.last_info,0)
        g=self.guard()
        with patch.object(g,'mounted_device',side_effect=[42,42,42,43]),patch('stage1.volume_guard.subprocess.run',return_value=self.reply()):
            with self.assertRaisesRegex(VolumeUnavailable,'changed'):g.check_identity(force=True)
        self.assertEqual(g.last_info,0)
