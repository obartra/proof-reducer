"""Measure the complete verification command, including fetch and compilation."""
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import time


def group_rss(group):
    pages = 0
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = stat.read_text().rsplit(")", 1)[1].split()
            if int(fields[2]) == group:
                pages += int(fields[21])
        except (OSError, ValueError, IndexError):
            continue
    return pages * os.sysconf("SC_PAGE_SIZE")


root = Path(sys.argv[1]).resolve()
start = time.monotonic()
free = minimum = shutil.disk_usage(root).free
peak = 0
with subprocess.Popen(["./verify.sh"], cwd=root, start_new_session=True) as process:
    while True:
        minimum = min(minimum, shutil.disk_usage(root).free)
        peak = max(peak, group_rss(process.pid))
        try:
            code = process.wait(timeout=0.25)
            break
        except subprocess.TimeoutExpired:
            pass
measurement = dict(seconds=time.monotonic() - start, initial_free_bytes=free,
                   sampled_disk_growth_bytes=free - minimum,
                   largest_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                   sampled_group_rss_bytes=peak, exit_code=code)
print("PROJECT_METRICS", json.dumps(measurement), flush=True)
raise SystemExit(code)
