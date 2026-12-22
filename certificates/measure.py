"""Measure the complete verification command, including fetch and compilation."""
import json
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import time

root = Path(sys.argv[1]).resolve()
start = time.monotonic()
free = minimum = shutil.disk_usage(root).free
peak = Path("/sys/fs/cgroup/memory.peak")
with subprocess.Popen(["./verify.sh"], cwd=root) as process:
    while True:
        minimum = min(minimum, shutil.disk_usage(root).free)
        try:
            code = process.wait(timeout=0.25)
            break
        except subprocess.TimeoutExpired:
            pass
measurement = dict(seconds=time.monotonic() - start, initial_free_bytes=free,
                   sampled_disk_growth_bytes=free - minimum,
                   largest_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                   runner_cgroup_peak_bytes=peak.read_text().strip() if peak.exists() else None,
                   exit_code=code)
print("PROJECT_METRICS", json.dumps(measurement), flush=True)
raise SystemExit(code)
