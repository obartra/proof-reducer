# Release export: machine-specific locations replaced with home/environment expressions.
"""One owned Actions run; 30 runner-minute/$0 block cap, finite deadline."""
import datetime, fcntl, json, math, os, subprocess, sys, time
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-generated')
F = Path(__file__).parent
run_id = int(sys.argv[1])
head = sys.argv[2]
out = F / 'ci'
out.mkdir(exist_ok=True)
lock = (F / 'heavy.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
policy = json.loads((F / 'block-policy.json').read_text())
deadline = policy['deadline'] - 300
branch = 'codex/stage1-generated-relaxation'
source_tree = subprocess.check_output(['git', 'rev-parse', head + ':stage1'], cwd=R, text=True).strip()
started = time.time()
cancelled = False
last_snapshot = 0

def atomic(p, j):
    data = (json.dumps(j, indent=2) + '\n').encode()
    v = os.statvfs(F)
    assert v.f_bavail * v.f_frsize > 15000000000 + len(data) + 65536, 'internal hard floor: refuse CI evidence export'
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_bytes(data)
    tmp.replace(p)

def api(route):
    r = subprocess.run(['gh', 'api', route], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return json.loads(r.stdout)

def epoch(s):
    return datetime.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp() if s else None
while True:
    now = time.time()
    try:
        run = api(f'repos/obartra/proof-reducer/actions/runs/{run_id}')
        jobs = api(f'repos/obartra/proof-reducer/actions/runs/{run_id}/jobs?per_page=100')['jobs']
        assert run['head_sha'] == head and run['head_branch'] == branch and (run['path'] == '.github/workflows/stage1-fixtures.yml'), 'not the owned run; never cancel another run'
    except Exception as exc:
        atomic(out / f'api-error-{time.time_ns()}.json', dict(at=now, error=str(exc), run_id=run_id))
        print(json.dumps(dict(error=str(exc), run_id=run_id)), flush=True)
        if now >= deadline:
            raise
        time.sleep(10)
        continue
    durations = [max(0, (epoch(j['completed_at']) or now) - epoch(j['started_at'])) for j in jobs if j.get('started_at')]
    seconds = sum(durations)
    rounded = sum((math.ceil(s / 60) for s in durations))
    active = [dict(name=j['name'], status=j['status'], conclusion=j.get('conclusion'), current_step=next((s['name'] for s in j.get('steps', []) if s['status'] == 'in_progress'), None)) for j in jobs]
    row = dict(at=now, run_id=run_id, url=run['html_url'], head_sha=head, stage1_tree=source_tree, status=run['status'], conclusion=run.get('conclusion'), runner_seconds=seconds, rounded_minutes=rounded, wall_seconds=now - started, jobs=active, cancel_requested=cancelled, cost_authorization='Standing user confirmation of included free quota or $0 limit; one run configured22runner-min; block cap30')
    atomic(out / 'current.json', row)
    with (out / 'samples.jsonl').open('a') as log:
        log.write(json.dumps(row) + '\n')
    if now - last_snapshot >= 55 or run['status'] == 'completed':
        atomic(out / f'{int(now)}-run.json', run)
        atomic(out / f'{int(now)}-jobs.json', jobs)
        print(json.dumps(row), flush=True)
        last_snapshot = now
    if run['status'] == 'completed':
        row['all_jobs_success'] = all((j.get('conclusion') == 'success' for j in jobs))
        atomic(out / 'final.json', row)
        break
    if not cancelled and (seconds >= 29 * 60 or rounded >= 29 or now >= deadline):
        r = subprocess.run(['gh', 'api', '-X', 'POST', f'repos/obartra/proof-reducer/actions/runs/{run_id}/cancel'], capture_output=True, text=True)
        atomic(out / 'cancellation.json', dict(at=time.time(), reason='30runner-minute cap with cancellation margin or block finalization deadline', run_id=run_id, head_sha=head, runner_seconds=seconds, rounded_minutes=rounded, exit_code=r.returncode, stdout=r.stdout, stderr=r.stderr))
        cancelled = True
    time.sleep(10)
