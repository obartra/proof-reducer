import subprocess
import sys
import time
import unittest

from .profiling import elapsed, snapshot, PhaseProfile


class ProfilingTests(unittest.TestCase):
    def test_phase_failure_is_observed_without_suppressing_error(self):
        profile = PhaseProfile()
        with self.assertRaisesRegex(ValueError, 'original failure'):
            with profile:
                raise ValueError('original failure')
        self.assertEqual(profile.result['status'], 'failed')
        self.assertFalse(profile.thread.is_alive())
        self.assertGreater(profile.result['memory_samples'], 0)
        self.assertGreater(profile.result['peak_rss_bytes'], 0)

    def test_driver_and_waited_child_cpu_are_separate_and_inclusive(self):
        before = snapshot()
        until = time.process_time() + .03
        while time.process_time() < until:
            pass
        subprocess.run([sys.executable, '-B', '-c',
                        'import time; end=time.process_time()+.04\n'
                        'while time.process_time()<end: pass'], check=True)
        row = elapsed(before)
        self.assertGreaterEqual(row['self_user_seconds'] + row['self_system_seconds'], .02)
        self.assertGreaterEqual(row['children_user_seconds'] + row['children_system_seconds'], .03)
        self.assertAlmostEqual(row['cpu_seconds'], sum(row[key] for key in (
            'self_user_seconds', 'self_system_seconds', 'children_user_seconds',
            'children_system_seconds')))
        self.assertGreater(row['wall_seconds'], 0)

    def test_sleep_is_wall_time_without_invented_cpu(self):
        before = snapshot()
        time.sleep(.04)
        row = elapsed(before)
        self.assertGreaterEqual(row['wall_seconds'], .03)
        self.assertEqual(row['children_user_seconds'], 0)
        self.assertEqual(row['children_system_seconds'], 0)
