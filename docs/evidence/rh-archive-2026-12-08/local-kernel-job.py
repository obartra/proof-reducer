# Release export: machine-specific locations replaced with home/environment expressions.
from pathlib import Path
import sys, os, fcntl, json, datetime
from stage1.archive_kernel import ArchiveRunner
from stage1.runtime import atomic
A = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs/rh-archive-1208')
e = A / 'checkpoints/local-kernel'
e.mkdir(exist_ok=True)
lock = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage2-runs/fold-s2-1205/heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
r = ArchiveRunner(e, 2400)
r.rss_limit_kib = 32 * 1024 * 1024
results = []
for pin in ['4.35.0', '4.34.1', '4.33.1']:
    t = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/cold-2026-11-30/lean-4.33.1-darwin_aarch64') if pin == '4.33.1' else Path(str(__import__('pathlib').Path.home()) + '/Documents/Codex/2026-11-30/new-chat/work/lean-' + pin + '-darwin_aarch64')
    os.environ.update(PATH=str(t / 'bin') + ':/opt/homebrew/bin:/usr/bin:/bin', LEAN_SYSROOT=str(t), LEAN_NUM_THREADS='1', STAGE1_FIXTURE_PIN='leanprover/lean4:v' + pin, STAGE1_FIXTURE_TIER='kernel', STAGE1_STREAM_CACHE=str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs/overnight-1201/native-helper-cache')
    os.environ.pop('ELAN_TOOLCHAIN', None)
    os.environ.pop('LEAN_PATH', None)
    test = 'stage1.test_archive.ArchiveNativeFixtures' if pin == '4.33.1' else 'stage1.fixture.IntegrationFixtures'
    os.environ['STAGE1_TEST_ARCHIVE_NATIVE'] = '1'
    with r.phase(pin + ' local kernel fixtures', 1000):
        receipt = r.run('local-kernel-' + pin, [sys.executable, '-B', '-m', 'unittest', '-v', test], A)
    results.append(dict(pin=pin, receipt=receipt))
    atomic(e / 'progress.json', dict(complete=False, results=results))
atomic(e / 'progress.json', dict(complete=True, results=results))
print(json.dumps(results), flush=True)
