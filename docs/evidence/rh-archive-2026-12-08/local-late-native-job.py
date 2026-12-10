# Release export: machine-specific locations replaced with home/environment expressions.
from pathlib import Path
import sys, fcntl, json, os
from stage1.archive_kernel import ArchiveRunner
from stage1.runtime import atomic
A = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs/rh-archive-1208')
lock = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage2-runs/fold-s2-1205/heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
e = A / 'checkpoints/late-native'
e.mkdir(exist_ok=True)
os.environ['STAGE1_TEST_ARCHIVE_NATIVE'] = '1'
os.environ['STAGE1_FIXTURE_PIN'] = 'leanprover/lean4:v4.33.1'
os.environ['STAGE1_FIXTURE_TIER'] = 'kernel'
os.environ.pop('LEAN_PATH', None)
os.environ.pop('ELAN_TOOLCHAIN', None)
r = ArchiveRunner(e, 600)
r.rss_limit_kib = 32 * 1024 ** 2
receipt = r.run('native-433-sidecar-and-module-cut', [sys.executable, '-B', '-m', 'unittest', '-v', 'stage1.test_archive_cut.ArchiveCutNativeFixtures'], A)
atomic(e / 'complete.json', receipt)
print(json.dumps(receipt), flush=True)
