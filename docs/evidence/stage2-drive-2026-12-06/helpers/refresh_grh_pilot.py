# Release export: machine-specific locations replaced with home/environment expressions.
"""Bounded read-only refresh of the saved GRH cohort; no project build."""
import fcntl, json, os, pathlib, sys, time
sys.path.insert(0, str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage2-folding')
from stage1.runtime import atomic, sha
from stage2.paths import G, load, volume_policy
policy = volume_policy()
policy.check(G)
lock = (G / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
from stage2.transaction import Transaction
from stage2.refresh import refresh
start = time.time()
t = Transaction('grh')
saved = G / 'grh/pilot-resume-resource-held.json'
plans = load(saved)
assert isinstance(plans, list) and 0 < len(plans) <= 100
out = G / 'grh/pilot-drive-1206-refresh'
policy.check(out)
out.mkdir()
with t.runner.phase('saved pilot source and native-call refresh; no baseline build', 900):
    refreshed = refresh(t, plans, [], out)
output = G / 'grh/pilot-drive-1206-plans.json'
atomic(output, refreshed)
atomic(out / 'completion.json', dict(at=time.time(), wall_seconds=time.time() - start, saved_plans=str(saved), saved_sha256=sha(saved), before=len(plans), after=len(refreshed), output=str(output), output_sha256=sha(output), script_sha256=sha(pathlib.Path(__file__)), folding_sha256=sha(pathlib.Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage2-folding/stage2/folding.py')), refresh_sha256=sha(pathlib.Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage2-folding/stage2/refresh.py')), no_baseline_build=True, peak_rss_bytes=t.runner.peak * 1024, minimum_external_free=t.runner.minimum_free_bytes, minimum_internal_free=policy.minimum_internal_free))
print(json.dumps(dict(output=str(output), plans=len(refreshed), wall_seconds=time.time() - start)), flush=True)
