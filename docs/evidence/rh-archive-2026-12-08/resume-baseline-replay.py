# Release export: machine-specific locations replaced with home/environment expressions.
"""Resume exact stock replay; explicit deadline required, no hosted work."""
import argparse, datetime, time, sys, json
from pathlib import Path
from stage1.archive_kernel import ArchiveRunner, main
p = argparse.ArgumentParser()
g = p.add_mutually_exclusive_group(required=True)
g.add_argument('--until-utc')
g.add_argument('--seconds', type=int)
p.add_argument('--chunk-size', type=int, default=16)
p.add_argument('--chunk-seconds', type=int, default=1200)
a = p.parse_args()
stop = datetime.datetime.fromisoformat(a.until_utc.replace('Z', '+00:00')).timestamp() if a.until_utc else time.time() + a.seconds
seconds = int(stop - time.time())
if seconds > 28800:
    raise SystemExit('Refuse more than an eight-hour block')
if seconds <= 60:
    raise SystemExit('Not enough time before the requested stop')
ArchiveRunner.rss_limit_kib = 32 * 1024 ** 2
B = Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs/rh-archive-1207')
main(['--project', str(B / 'closure-project'), '--toolchain', str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/cold-2026-11-30/lean-4.33.1-darwin_aarch64', '--measurement', str(B / 'checkpoints/measurement'), '--baseline-copy', str(B / 'checkpoints/native-copy'), '--out', str(B / 'checkpoints/kernel'), '--seconds', str(seconds), '--chunk-size', str(a.chunk_size), '--chunk-seconds', str(a.chunk_seconds)])
